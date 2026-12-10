"""LLM adapters.

- MockLLM: deterministic rules/templates, requires no network or API key.
- DeepSeekLLM: OpenAI-compatible chat completions, forced JSON output.
- LLMService: single entry point; every DeepSeek failure (missing key, network,
  timeout, invalid JSON) is surfaced as an explicit fallback to MockLLM, never
  disguised as a successful model call.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import settings as env_settings
from ..text_utils import count_words
from .mock_generators import generate_mock

# DeepSeek public list prices (CNY / 1M tokens), used for estimates only.
INPUT_PRICE_PER_M = 1.0
OUTPUT_PRICE_PER_M = 2.0


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult:
    data: dict[str, Any]
    raw_text: str
    provider: str
    model: str
    tokens: int
    prompt_tokens: int
    completion_tokens: int
    cost: float
    latency_ms: int
    fallback: bool = False
    fallback_reason: str = ""
    logs: list[str] = field(default_factory=list)


def estimate_tokens(text: str) -> int:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text or ""))
    latin = len(re.findall(r"[a-zA-Z0-9_]+", text or ""))
    punctuation = len(text or "") - cjk
    return max(1, int(cjk * 1.05 + latin * 1.4 + punctuation * 0.25))


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    return round(
        prompt_tokens / 1_000_000 * INPUT_PRICE_PER_M
        + completion_tokens / 1_000_000 * OUTPUT_PRICE_PER_M,
        6,
    )


def extract_json(text: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating ```json fences and leading prose."""
    if not text:
        raise LLMError("模型返回为空")
    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.S)
    if fenced:
        stripped = fenced.group(1)
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start == -1 or end <= start:
            raise LLMError("模型返回不是合法 JSON 对象") from None
        try:
            parsed = json.loads(stripped[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"JSON 解析失败：{exc.msg} (line {exc.lineno})") from None
    if not isinstance(parsed, dict):
        raise LLMError("模型返回的 JSON 顶层必须是对象")
    return parsed


class MockLLM:
    """Deterministic mock model. No randomness, no network."""

    model_name = "mock-rules-v1"

    def generate(
        self,
        *,
        purpose: str,
        key: str,
        ctx: dict[str, Any],
        system_prompt: str,
        user_prompt: str,
        schema: dict[str, Any],
        latency_ms: int = 0,
    ) -> LLMResult:
        started = time.perf_counter()
        if latency_ms > 0:
            time.sleep(latency_ms / 1000)
        data = generate_mock(purpose, ctx, schema, key=key)
        raw = json.dumps(data, ensure_ascii=False, indent=2)
        prompt_tokens = estimate_tokens(system_prompt + "\n" + user_prompt)
        completion_tokens = estimate_tokens(raw)
        return LLMResult(
            data=data,
            raw_text=raw,
            provider="mock",
            model=self.model_name,
            tokens=prompt_tokens + completion_tokens,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost=estimate_cost(prompt_tokens, completion_tokens),
            latency_ms=max(latency_ms, int((time.perf_counter() - started) * 1000)),
            logs=["MockLLM 命中确定性规则生成器，未发起任何网络请求"],
        )


class DeepSeekLLM:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        timeout_seconds: int,
    ) -> LLMResult:
        started = time.perf_counter()
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                    + "\n\n严格要求：只输出一个合法 JSON 对象，不要 Markdown 代码块，不要额外解释。",
                },
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            with httpx.Client(timeout=max(2, timeout_seconds - 0.5)) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions", json=payload, headers=headers
                )
        except httpx.TimeoutException as exc:
            raise LLMError(f"DeepSeek 请求超时（>{timeout_seconds}s）") from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"DeepSeek 网络错误：{exc}") from exc

        if response.status_code >= 400:
            raise LLMError(f"DeepSeek HTTP {response.status_code}: {response.text[:240]}")
        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"DeepSeek 响应结构异常：{exc}") from exc

        data = extract_json(content)
        usage = body.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or estimate_tokens(system_prompt + user_prompt))
        completion_tokens = int(usage.get("completion_tokens") or estimate_tokens(content))
        return LLMResult(
            data=data,
            raw_text=content,
            provider="deepseek",
            model=body.get("model") or self.model,
            tokens=prompt_tokens + completion_tokens,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost=estimate_cost(prompt_tokens, completion_tokens),
            latency_ms=int((time.perf_counter() - started) * 1000),
            logs=[f"DeepSeek 调用成功，模型 {body.get('model') or self.model}"],
        )


MOCK = MockLLM()


def run_llm(
    *,
    purpose: str,
    key: str,
    ctx: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    schema: dict[str, Any],
    mode: str,
    temperature: float,
    timeout_seconds: int,
    mock_latency_ms: int = 0,
    deepseek_model: str | None = None,
    deepseek_base_url: str | None = None,
    api_key: str | None = None,
) -> LLMResult:
    """Execute with the requested provider and explicitly fall back to MockLLM."""
    prefer_deepseek = mode == "deepseek"
    fallback_reason = ""
    resolved_key = (api_key or env_settings.DEEPSEEK_API_KEY or "").strip()

    if prefer_deepseek:
        if not resolved_key:
            fallback_reason = "未配置 DEEPSEEK_API_KEY（环境变量或设置页），已显式降级到 Mock LLM"
        else:
            try:
                client = DeepSeekLLM(
                    resolved_key,
                    deepseek_base_url or env_settings.DEEPSEEK_BASE_URL,
                    deepseek_model or env_settings.DEEPSEEK_MODEL,
                )
                result = client.generate(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    timeout_seconds=timeout_seconds,
                )
                result.logs.append("真实模型调用成功，未使用 Mock")
                return result
            except LLMError as exc:
                fallback_reason = f"DeepSeek 调用失败，已降级到 Mock LLM：{exc}"
            except Exception as exc:  # defensive: never let provider crashes masquerade as success
                fallback_reason = f"DeepSeek 调用异常，已降级到 Mock LLM：{type(exc).__name__}: {exc}"

    started = time.perf_counter()
    mock_result = MOCK.generate(
        purpose=purpose,
        key=key,
        ctx=ctx,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        schema=schema,
        latency_ms=mock_latency_ms if not prefer_deepseek or fallback_reason else 0,
    )
    if fallback_reason:
        mock_result.fallback = True
        mock_result.fallback_reason = fallback_reason
        mock_result.logs.append(fallback_reason)
    else:
        mock_result.logs.append("当前为 Mock 模式，未调用真实模型")
    return mock_result
