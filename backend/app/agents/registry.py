"""Agent registry and unified runtime.

Every agent - builtin or user-defined - goes through ``AgentRegistry.execute``:
input schema check -> prompt rendering -> LLM provider (Mock/DeepSeek) ->
output schema check -> structured result. Failures are explicit and typed.
"""
from __future__ import annotations

import copy
import json
import time
from typing import Any

from .base import AgentExecution, log_entry
from .llm import LLMError, run_llm
from .mock_generators import GENERATORS
from .prompts import build_user_prompt
from .validation import check_schema, validate_instance

GENERIC_PURPOSE = "generic"


class AgentRegistry:
    """Purpose registry shared by builtin and custom agents."""

    def __init__(self) -> None:
        self._purposes: dict[str, str] = {GENERIC_PURPOSE: "通用结构化智能体"}
        for purpose in GENERATORS:
            self._purposes[purpose] = purpose

    def purposes(self) -> list[str]:
        return sorted(self._purposes)

    def has_purpose(self, purpose: str) -> bool:
        return purpose in self._purposes

    def register(self, purpose: str, label: str) -> None:
        self._purposes[purpose] = label

    # ------------------------------------------------------------------ execute
    def execute(
        self,
        agent: Any,
        input_data: dict[str, Any],
        *,
        settings: dict[str, Any],
        mode_override: str | None = None,
        timeout_override: int | None = None,
        latency_override: int | None = None,
        max_retries_override: int | None = None,
    ) -> AgentExecution:
        started = time.perf_counter()
        logs: list[dict[str, Any]] = []
        key = getattr(agent, "key", "agent")
        name = getattr(agent, "name", key)
        purpose = getattr(agent, "handler_key", GENERIC_PURPOSE) or GENERIC_PURPOSE
        schema = getattr(agent, "output_schema", {}) or {}
        input_schema = getattr(agent, "input_schema", {}) or {}
        timeout_seconds = int(timeout_override or getattr(agent, "timeout_seconds", 20) or 20)
        model_mode = getattr(agent, "model_mode", "inherit") or "inherit"
        mode = settings.get("model_mode", "mock") if model_mode == "inherit" else model_mode
        if mode_override:
            mode = mode_override
        if mode not in {"mock", "deepseek"}:
            mode = "mock"

        logs.append(log_entry("info", f"智能体「{name}」启动，模式={mode}，超时={timeout_seconds}s"))

        schema_problems = check_schema(schema)
        if schema_problems:
            message = "输出 Schema 非法：" + "；".join(schema_problems)
            logs.append(log_entry("error", message))
            return AgentExecution(
                ok=False,
                error=message,
                provider=mode,
                logs=logs,
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

        if input_schema:
            input_errors = validate_instance(input_data, input_schema)
            if input_errors:
                message = "输入未通过 JSON Schema 校验：" + "；".join(input_errors[:4])
                logs.append(log_entry("error", message))
                return AgentExecution(
                    ok=False,
                    error=message,
                    input_errors=input_errors,
                    provider=mode,
                    logs=logs,
                    latency_ms=int((time.perf_counter() - started) * 1000),
                )
            logs.append(log_entry("info", "输入 Schema 校验通过"))

        # Deliberate fault injection (simulation only, always clearly labelled).
        failure = getattr(agent, "simulate_failure", "none") or "none"
        if failure == "error":
            logs.append(log_entry("error", "故障注入：模拟智能体运行时异常"))
            return AgentExecution(
                ok=False,
                error="故障注入：模拟智能体运行时错误（simulate_failure=error）",
                provider=mode,
                logs=logs,
                latency_ms=int((time.perf_counter() - started) * 1000),
            )
        if failure == "timeout":
            sleep_for = min(timeout_seconds + 1, 8)
            logs.append(log_entry("warn", f"故障注入：故意休眠 {sleep_for}s 以触发超时"))
            time.sleep(sleep_for)
            return AgentExecution(
                ok=False,
                error=f"故障注入：步骤执行超过 {timeout_seconds}s（模拟超时）",
                provider=mode,
                logs=logs,
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

        ctx: dict[str, Any] = dict(input_data)
        ctx.setdefault("prior_steps", input_data.get("prior_steps") or {})
        ctx.setdefault("step_labels", input_data.get("step_labels") or {})
        ctx["absolute_words"] = settings.get("absolute_words") or []
        ctx["compliance_words"] = settings.get("compliance_words") or []
        ctx["seed_key"] = key

        system_prompt = getattr(agent, "system_prompt", "") or "你是一名严谨的电商营销智能体，只输出 JSON。"
        template = getattr(agent, "prompt_template", "") or ""
        try:
            user_prompt = build_user_prompt(template, ctx)
        except Exception as exc:  # pragma: no cover - rendering is defensive
            message = f"提示词渲染失败：{exc}"
            logs.append(log_entry("error", message))
            return AgentExecution(ok=False, error=message, provider=mode, logs=logs)

        logs.append(log_entry("info", f"提示词渲染完成（{len(user_prompt)} 字符），调用 {mode} 提供方"))
        mock_latency = latency_override
        if mock_latency is None:
            mock_latency = int(settings.get("mock_latency_ms", 0) or 0)

        try:
            result = run_llm(
                purpose=purpose,
                key=key,
                ctx=ctx,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                schema=schema,
                mode=mode,
                temperature=float(getattr(agent, "temperature", 0.4) or 0.4),
                timeout_seconds=timeout_seconds,
                mock_latency_ms=max(0, mock_latency),
                deepseek_model=settings.get("deepseek_model"),
                deepseek_base_url=settings.get("deepseek_base_url"),
                api_key=settings.get("_deepseek_api_key") or settings.get("deepseek_api_key") or "",
            )
        except LLMError as exc:
            message = f"模型调用失败：{exc}"
            logs.append(log_entry("error", message))
            return AgentExecution(
                ok=False,
                error=message,
                provider=mode,
                logs=logs,
                prompt_preview=user_prompt[:1200],
                latency_ms=int((time.perf_counter() - started) * 1000),
            )
        except Exception as exc:  # never mask an unexpected provider failure as success
            message = f"模型调用异常：{type(exc).__name__}: {exc}"
            logs.append(log_entry("error", message))
            return AgentExecution(
                ok=False,
                error=message,
                provider=mode,
                logs=logs,
                prompt_preview=user_prompt[:1200],
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

        for line in result.logs:
            logs.append(log_entry("info" if result.provider == "deepseek" else "warn", line))
        if result.fallback:
            logs.append(log_entry("warn", f"已降级：{result.fallback_reason}"))

        data = result.data
        errors = validate_instance(data, schema) if schema else []
        used_fallback = result.fallback
        fallback_reason = result.fallback_reason
        latency_ms = result.latency_ms
        tokens = result.tokens
        prompt_tokens = result.prompt_tokens
        completion_tokens = result.completion_tokens
        cost = result.cost
        final_provider = result.provider
        final_model = result.model

        if errors and result.provider == "deepseek":
            reason = "DeepSeek 输出未通过输出 Schema 校验，已降级到 Mock LLM：" + "；".join(errors[:3])
            logs.append(log_entry("warn", reason))
            try:
                mock_result = run_llm(
                    purpose=purpose,
                    key=key,
                    ctx=ctx,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema=schema,
                    mode="mock",
                    temperature=float(getattr(agent, "temperature", 0.4) or 0.4),
                    timeout_seconds=timeout_seconds,
                    mock_latency_ms=0,
                )
                latency_ms += mock_result.latency_ms
                tokens += mock_result.tokens
                prompt_tokens += mock_result.prompt_tokens
                completion_tokens += mock_result.completion_tokens
                cost += mock_result.cost
                data = mock_result.data
                errors = validate_instance(data, schema) if schema else []
                used_fallback = True
                fallback_reason = reason
                final_provider = "mock"
                final_model = mock_result.model
                for line in mock_result.logs:
                    logs.append(log_entry("warn", line))
            except Exception as exc:
                logs.append(log_entry("error", f"降级 Mock 也失败：{exc}"))

        if failure == "invalid_schema":
            data = copy.deepcopy(data)
            required = list((schema or {}).get("required") or [])
            if required:
                data.pop(required[0], None)
                detail = f"故障注入：移除必填字段「{required[0]}」"
            elif isinstance(data, dict) and data:
                first_key = next(iter(data))
                data[first_key] = {"__invalid__": True}
                detail = f"故障注入：将字段「{first_key}」替换为非法类型"
            else:
                logs.append(log_entry("error", "故障注入失败：Schema 未声明 required 字段"))
                return AgentExecution(
                    ok=False,
                    error="故障注入：无法构造非法输出（输出 Schema 未声明 required/properties）",
                    provider=result.provider,
                    logs=logs,
                )
            errors = validate_instance(data, schema) if schema else ["故障注入：未声明 Schema，视为校验失败"]
            logs.append(log_entry("error", detail))

        latency_ms = max(latency_ms, int((time.perf_counter() - started) * 1000))
        if errors:
            message = "输出未通过 JSON Schema 校验：" + "；".join(errors[:5])
            logs.append(log_entry("error", message))
            return AgentExecution(
                ok=False,
                data=data,
                provider=final_provider,
                model=final_model,
                fallback=used_fallback,
                fallback_reason=fallback_reason,
                latency_ms=latency_ms,
                tokens=tokens,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost=cost,
                schema_valid=False,
                schema_errors=errors,
                logs=logs,
                prompt_preview=user_prompt[:1200],
                error=message,
            )

        logs.append(log_entry("info", f"输出 Schema 校验通过（{final_provider}/{final_model}）"))
        return AgentExecution(
            ok=True,
            data=data,
            provider=final_provider,
            model=final_model,
            fallback=used_fallback,
            fallback_reason=fallback_reason,
            latency_ms=latency_ms,
            tokens=tokens,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost=round(cost, 6),
            schema_valid=True,
            logs=logs,
            prompt_preview=user_prompt[:1200],
        )


registry = AgentRegistry()


def debug_agent_output(agent: Any, execution: AgentExecution) -> str:
    return json.dumps(
        {
            "agent": getattr(agent, "key", ""),
            "ok": execution.ok,
            "provider": execution.provider,
            "fallback": execution.fallback,
            "schema_valid": execution.schema_valid,
            "output": execution.data,
        },
        ensure_ascii=False,
        indent=2,
    )
