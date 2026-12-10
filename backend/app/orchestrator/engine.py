"""Task orchestration: pipeline snapshot, background execution, retries, degrade."""
from __future__ import annotations

import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from typing import Any

from sqlalchemy.orm import Session

from ..agents.base import AgentExecution, log_entry
from ..agents.registry import registry
from ..agents.validation import degrade_placeholder
from ..database import SessionLocal
from ..models import (
    AgentDefinition,
    GoalTemplate,
    Product,
    RunEvent,
    StepRun,
    TaskRun,
    UserProfile,
    now_ms,
)
from ..schemas import normalize_weights
from ..settings_store import get_settings
from .scoring import compute_run_score


class RunValidationError(ValueError):
    pass


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------
def user_snapshot(user: UserProfile) -> dict[str, Any]:
    return {
        "id": user.id,
        "name_masked": user.name_masked,
        "gender": user.gender,
        "age": user.age,
        "city": user.city,
        "city_tier": user.city_tier,
        "lifecycle_stage": user.lifecycle_stage,
        "preferred_categories": user.preferred_categories,
        "price_band": user.price_band,
        "activity_score": user.activity_score,
        "orders_count": user.orders_count,
        "total_spend": user.total_spend,
        "avg_order_value": user.avg_order_value,
        "last_active_days": user.last_active_days,
        "tags": user.tags,
        "demographics": user.demographics,
        "behavior_summary": user.behavior_summary,
        "orders": (user.orders or [])[:3],
        "reviews": (user.reviews or [])[:3],
        "phone_masked": user.phone_masked,
        "email_masked": user.email_masked,
        "consent_marketing": user.consent_marketing,
    }


def product_snapshot(product: Product) -> dict[str, Any]:
    return {
        "id": product.id,
        "title": product.title,
        "brand": product.brand,
        "category": product.category,
        "sub_category": product.sub_category,
        "sku": product.sku,
        "price": product.price,
        "original_price": product.original_price,
        "cost": product.cost,
        "stock": product.stock,
        "rating": product.rating,
        "review_count": product.review_count,
        "selling_points": product.selling_points,
        "attributes": product.attributes,
        "target_audience": product.target_audience,
        "comment_summary": product.comment_summary,
        "review_samples": product.review_samples,
        "accent": product.accent,
    }


def audience_stats(db: Session, product: Product) -> dict[str, Any]:
    users = db.query(UserProfile).all()
    relevant = [u for u in users if product.category in (u.preferred_categories or [])] or users
    tier_counter = Counter(u.city_tier for u in relevant)
    lifecycle_counter = Counter(u.lifecycle_stage for u in relevant)
    band_counter = Counter(u.price_band for u in relevant)
    tag_counter: Counter[str] = Counter()
    for user in relevant:
        tag_counter.update(user.tags or [])
    total = max(1, len(relevant))
    return {
        "sample_size": len(relevant),
        "city_tier_distribution": {key: round(count / total * 100, 1) for key, count in tier_counter.most_common()},
        "lifecycle_distribution": {key: round(count / total * 100, 1) for key, count in lifecycle_counter.most_common()},
        "price_band_distribution": {key: round(count / total * 100, 1) for key, count in band_counter.most_common()},
        "top_tags": [tag for tag, _ in tag_counter.most_common(8)],
    }


def catalog_candidates(db: Session, product: Product, limit: int = 5) -> list[dict[str, Any]]:
    candidates = (
        db.query(Product)
        .filter(Product.category == product.category, Product.id != product.id)
        .order_by(Product.rating.desc(), Product.price.asc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": item.id,
            "title": item.title,
            "brand": item.brand,
            "category": item.category,
            "price": item.price,
            "rating": item.rating,
            "selling_points": item.selling_points,
            "target_audience": item.target_audience,
            "accent": item.accent,
        }
        for item in candidates
    ]


def _add_event(db: Session, run_id: str, event_type: str, message: str, step_id: str | None = None, payload: dict | None = None) -> None:
    db.add(
        RunEvent(
            run_id=run_id,
            type=event_type,
            step_id=step_id,
            message=message,
            payload=payload or {},
        )
    )


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def create_run(db: Session, payload: dict[str, Any]) -> TaskRun:
    goal_key = payload.get("goal_key")
    goal = db.query(GoalTemplate).filter(GoalTemplate.key == goal_key).first()
    if not goal:
        raise RunValidationError(f"工作目的「{goal_key}」不存在")
    user = db.get(UserProfile, payload.get("user_id"))
    if not user:
        raise RunValidationError("用户不存在或已被删除")
    product = db.get(Product, payload.get("product_id"))
    if not product:
        raise RunValidationError("商品不存在或已被删除")

    pipeline_payload = payload.get("pipeline") or goal.default_pipeline or []
    if not pipeline_payload:
        raise RunValidationError("流水线不能为空，请至少选择一个智能体")
    if len(pipeline_payload) > 12:
        raise RunValidationError("单次任务最多 12 个步骤")

    pipeline_snapshot: list[dict[str, Any]] = []
    used_keys: set[str] = set()
    for index, entry in enumerate(pipeline_payload):
        agent_key = entry.get("agent_key") if isinstance(entry, dict) else str(entry)
        agent = db.query(AgentDefinition).filter(AgentDefinition.key == agent_key).first()
        if not agent:
            raise RunValidationError(f"第 {index + 1} 步引用的智能体「{agent_key}」不存在")
        if not agent.enabled:
            raise RunValidationError(f"智能体「{agent.name}」已停用，请先启用或从流水线移除")
        step_key = agent.key
        suffix = 2
        while step_key in used_keys:
            step_key = f"{agent.key}_{suffix}"
            suffix += 1
        used_keys.add(step_key)
        critical = bool(entry.get("critical", True)) if isinstance(entry, dict) else True
        timeout = int(
            (entry.get("timeout_seconds") if isinstance(entry, dict) else None)
            or agent.timeout_seconds
            or 20
        )
        retries = int(
            (entry.get("max_retries") if isinstance(entry, dict) else None)
            if isinstance(entry, dict) and entry.get("max_retries") is not None
            else agent.max_retries
        )
        label = (entry.get("label") if isinstance(entry, dict) else None) or agent.name
        pipeline_snapshot.append(
            {
                "step_key": step_key,
                "agent_id": agent.id,
                "agent_key": agent.key,
                "agent_name": agent.name,
                "agent_version": agent.version,
                "label": label,
                "critical": critical,
                "timeout_seconds": max(1, min(120, timeout)),
                "max_retries": max(0, min(5, retries)),
                "handler_key": agent.handler_key,
            }
        )

    app_settings = get_settings(db)
    weights = normalize_weights(payload.get("weights") or goal.weight_template)
    if not weights:
        raise RunValidationError("评分权重必须至少包含一个正数")
    params = {
        "channel": payload.get("channel", "小红书"),
        "tone": payload.get("tone", "真诚种草"),
        "budget": float(payload.get("budget", 5000)),
        "compute_budget": float(payload.get("compute_budget", 0.05)),
        "copies_count": int(payload.get("copies_count", 5)),
    }
    input_snapshot = {
        "user": user_snapshot(user),
        "product": product_snapshot(product),
        "goal": {
            "key": goal.key,
            "name": goal.name,
            "description": goal.description,
            "purpose": goal.purpose,
            "deliverables": goal.deliverables,
        },
        "params": params,
        "audience_stats": audience_stats(db, product),
        "catalog_candidates": catalog_candidates(db, product),
        "model_mode": app_settings.get("model_mode", "mock"),
    }
    run = TaskRun(
        goal_key=goal.key,
        goal_name=goal.name,
        status="pending",
        progress=0,
        input_snapshot=input_snapshot,
        pipeline_snapshot=pipeline_snapshot,
        weights=weights,
        user_id=user.id,
        product_id=product.id,
        channel=params["channel"],
        tone=params["tone"],
        budget=params["budget"],
        compute_budget=params["compute_budget"],
        copies_count=params["copies_count"],
        model_mode_requested=app_settings.get("model_mode", "mock"),
        model_mode_used="",
    )
    db.add(run)
    db.flush()
    for index, step in enumerate(pipeline_snapshot):
        db.add(
            StepRun(
                run_id=run.id,
                step_index=index,
                step_key=step["step_key"],
                agent_id=step["agent_id"],
                agent_key=step["agent_key"],
                agent_name=step["agent_name"],
                agent_version=step["agent_version"],
                label=step["label"],
                critical=step["critical"],
                max_retries=step["max_retries"],
                status="pending",
                progress=0,
            )
        )
    _add_event(
        db,
        run.id,
        "run_created",
        f"任务已创建：{goal.name} / {len(pipeline_snapshot)} 个步骤",
        payload={"goal_key": goal.key, "step_count": len(pipeline_snapshot)},
    )
    db.commit()
    db.refresh(run)
    return run


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------
def _execute_with_timeout(
    agent: AgentDefinition,
    step_input: dict[str, Any],
    app_settings: dict[str, Any],
    timeout_seconds: int,
    latency_override: int | None,
) -> AgentExecution:
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix=f"agent-{agent.key}")
    try:
        future = executor.submit(
            registry.execute,
            agent,
            step_input,
            settings=app_settings,
            timeout_override=timeout_seconds,
            latency_override=latency_override,
        )
        try:
            return future.result(timeout=timeout_seconds)
        except FutureTimeoutError:
            return AgentExecution(
                ok=False,
                error=f"步骤超时：超过 {timeout_seconds}s 未返回",
                provider="mock",
                logs=[log_entry("error", f"步骤超时（>{timeout_seconds}s），已中止等待")],
                latency_ms=timeout_seconds * 1000,
            )
        except Exception as exc:
            return AgentExecution(
                ok=False,
                error=f"智能体执行异常：{type(exc).__name__}: {exc}",
                provider="mock",
                logs=[log_entry("error", f"智能体执行异常：{exc}")],
            )
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def execute_run_sync(run_id: str, *, latency_override: int | None = None) -> None:
    """Run a task to completion in the current thread (tests, seed, CLI)."""
    db = SessionLocal()
    try:
        run = db.get(TaskRun, run_id)
        if not run or run.status != "pending":
            return
        _execute_run(db, run, latency_override=latency_override)
    finally:
        db.close()


def start_run_background(run_id: str) -> None:
    thread = threading.Thread(
        target=execute_run_sync,
        kwargs={"run_id": run_id},
        name=f"run-{run_id}",
        daemon=True,
    )
    thread.start()


def _execute_run(db: Session, run: TaskRun, *, latency_override: int | None = None) -> None:
    steps = sorted(run.steps, key=lambda step: step.step_index)
    app_settings = get_settings(db)
    if latency_override is not None:
        app_settings["mock_latency_ms"] = latency_override
    run_id = run.id
    run.status = "running"
    run.started_at = now_ms()
    run.progress = 1
    _add_event(db, run.id, "run_started", f"任务开始执行，共 {len(steps)} 个步骤")
    db.commit()

    snapshot = run.input_snapshot or {}
    prior_outputs: dict[str, Any] = {}
    step_labels: dict[str, str] = {step.step_key: step.label for step in steps}
    providers: set[str] = set()

    try:
        for index, step in enumerate(steps):
            agent = db.get(AgentDefinition, step.agent_id or "")
            if not agent or not agent.enabled:
                error = "智能体不存在或已停用"
                step.status = "failed"
                step.error = error
                step.progress = 100
                step.finished_at = now_ms()
                step.logs = [log_entry("error", error)]
                run.status = "failed"
                run.error_message = f"步骤「{step.label}」{error}"
                _add_event(db, run.id, "step_finished", run.error_message, step.id, {"status": "failed"})
                db.commit()
                break

            step_input = {
                **snapshot,
                "goal": snapshot.get("goal", {}),
                "params": snapshot.get("params", {}),
                "user": snapshot.get("user", {}),
                "product": snapshot.get("product", {}),
                "audience_stats": snapshot.get("audience_stats", {}),
                "catalog_candidates": snapshot.get("catalog_candidates", []),
                "channel": run.channel,
                "tone": run.tone,
                "budget": run.budget,
                "compute_budget": run.compute_budget,
                "copies_count": run.copies_count,
                "prior_steps": prior_outputs,
                "step_labels": step_labels,
            }
            step.status = "running"
            step.started_at = now_ms()
            step.progress = 15
            timeout_seconds = int(
                (run.pipeline_snapshot or [{}])[index].get("timeout_seconds") or agent.timeout_seconds or 20
            )
            step.input_snapshot = {
                "user_id": run.user_id,
                "product_id": run.product_id,
                "user_tags": (snapshot.get("user") or {}).get("tags", []),
                "product_title": (snapshot.get("product") or {}).get("title"),
                "product_selling_points": (snapshot.get("product") or {}).get("selling_points", []),
                "channel": run.channel,
                "tone": run.tone,
                "copies_count": run.copies_count,
                "prior_step_keys": list(prior_outputs.keys()),
                "goal": snapshot.get("goal", {}),
                "params": snapshot.get("params", {}),
            }
            step.logs = [log_entry("info", f"步骤 {index + 1}/{len(steps)} 开始，智能体「{agent.name}」v{agent.version}")]
            run.progress = max(run.progress, int(index / max(1, len(steps)) * 100))
            _add_event(db, run.id, "step_started", f"开始步骤：{step.label}", step.id, {"step_key": step.step_key})
            db.commit()

            attempts_allowed = max(0, step.max_retries) + 1
            execution: AgentExecution | None = None
            step.progress = 45
            db.commit()
            for attempt in range(1, attempts_allowed + 1):
                step.attempts = attempt
                step.logs = (step.logs or []) + [
                    log_entry("info", f"第 {attempt}/{attempts_allowed} 次尝试（超时 {timeout_seconds}s）")
                ]
                _add_event(
                    db,
                    run.id,
                    "step_attempt",
                    f"{step.label}：第 {attempt} 次尝试",
                    step.id,
                    {"attempt": attempt, "max_attempts": attempts_allowed},
                )
                db.commit()
                execution = _execute_with_timeout(
                    agent,
                    step_input,
                    app_settings,
                    timeout_seconds,
                    latency_override,
                )
                step.logs = (step.logs or []) + execution.logs
                if execution.ok:
                    break
                step.error = execution.error
                if attempt < attempts_allowed:
                    step.logs.append(log_entry("warn", f"尝试失败，准备重试：{execution.error}"))
                    db.commit()
                    time.sleep(0.15)
            assert execution is not None

            step.tokens = execution.tokens
            step.cost = execution.cost
            step.latency_ms = execution.latency_ms
            step.prompt_preview = execution.prompt_preview
            step.finished_at = now_ms()
            step.progress = 100
            step.model_used = execution.provider
            providers.add(execution.provider)

            if execution.ok:
                step.output = execution.data
                step.error = ""
                step.degraded = execution.fallback
                step.status = "degraded" if execution.fallback else "success"
                step.fallback_reason = execution.fallback_reason
                prior_outputs[step.step_key] = execution.data
                prior_outputs[step.agent_key] = execution.data
                run.degraded_steps = sum(1 for item in steps if item.status == "degraded")
                step.logs.append(
                    log_entry(
                        "warn" if execution.fallback else "info",
                        f"步骤完成：{step.status}，耗时 {execution.latency_ms}ms，token {execution.tokens}",
                    )
                )
                _add_event(
                    db,
                    run.id,
                    "step_finished",
                    f"步骤完成：{step.label}（{step.status}）",
                    step.id,
                    {"status": step.status, "latency_ms": execution.latency_ms, "tokens": execution.tokens, "cost": execution.cost},
                )
            else:
                step.error = execution.error or "未知错误"
                step.logs.append(log_entry("error", f"步骤失败：{step.error}"))
                if step.critical:
                    step.status = "failed"
                    run.status = "failed"
                    run.error_message = f"关键步骤「{step.label}」失败：{step.error}"
                    run.failed_steps = sum(1 for item in steps if item.status == "failed")
                    _add_event(
                        db,
                        run.id,
                        "step_finished",
                        f"关键步骤失败：{step.label}",
                        step.id,
                        {"status": "failed", "error": step.error},
                    )
                    db.commit()
                    break
                # Non-critical: explicit degraded placeholder so the pipeline can continue.
                step.status = "degraded"
                step.degraded = True
                step.fallback_reason = step.error
                step.output = degrade_placeholder(agent.output_schema or {}, step.error)
                prior_outputs[step.step_key] = step.output
                prior_outputs[step.agent_key] = step.output
                run.degraded_steps = sum(1 for item in steps if item.status == "degraded")
                _add_event(
                    db,
                    run.id,
                    "step_finished",
                    f"非关键步骤降级继续：{step.label}",
                    step.id,
                    {"status": "degraded", "error": step.error},
                )

            run.total_latency_ms = sum(item.latency_ms or 0 for item in steps)
            run.total_tokens = sum(item.tokens or 0 for item in steps)
            run.total_cost = round(sum(item.cost or 0 for item in steps), 6)
            finished_count = sum(1 for item in steps if item.status != "pending")
            run.progress = int(finished_count / max(1, len(steps)) * 100)
            db.commit()

        finished_at = now_ms()
        if run.status == "running":
            run.status = "degraded" if any(step.status == "degraded" for step in steps) else "success"
        run.finished_at = finished_at
        run.total_latency_ms = sum(item.latency_ms or 0 for item in steps)
        run.total_tokens = sum(item.tokens or 0 for item in steps)
        run.total_cost = round(sum(item.cost or 0 for item in steps), 6)
        run.degraded_steps = sum(1 for step in steps if step.status == "degraded")
        run.failed_steps = sum(1 for step in steps if step.status == "failed")
        if run.status in {"success", "degraded"}:
            run.progress = 100
        else:
            run.progress = int(sum(1 for step in steps if step.status != "pending") / max(1, len(steps)) * 100)
        run.model_mode_used = "deepseek" if "deepseek" in providers else "mock"
        db.commit()

        try:
            score = compute_run_score(db, run)
            _add_event(
                db,
                run.id,
                "score_computed",
                f"评分完成：{score['total']} 分（{score['grade']}）",
                payload={"total": score["total"], "grade": score["grade"]},
            )
        except Exception as exc:  # scoring failure must not fake a successful task
            run.error_message = (run.error_message + f"；评分失败：{exc}").strip("；")
            _add_event(db, run.id, "score_failed", f"评分失败：{exc}")
            db.commit()

        _add_event(
            db,
            run.id,
            "run_finished",
            f"任务结束：{run.status}，进度 {run.progress}%，总分 {run.score_total}",
            payload={"status": run.status, "progress": run.progress, "score": run.score_total},
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        failed_run = db.get(TaskRun, run_id)
        if failed_run:
            failed_run.status = "failed"
            failed_run.error_message = f"任务执行异常：{type(exc).__name__}: {exc}"
            failed_run.finished_at = now_ms()
            _add_event(db, failed_run.id, "run_failed", failed_run.error_message)
            try:
                compute_run_score(db, failed_run)
            except Exception:
                pass
            db.commit()


def rerun_payload(run: TaskRun) -> dict[str, Any]:
    return {
        "goal_key": run.goal_key,
        "user_id": run.user_id,
        "product_id": run.product_id,
        "channel": run.channel,
        "tone": run.tone,
        "budget": run.budget,
        "compute_budget": run.compute_budget,
        "copies_count": run.copies_count,
        "weights": run.weights,
        "pipeline": [
            {
                "agent_key": step.get("agent_key"),
                "label": step.get("label"),
                "critical": step.get("critical", True),
                "timeout_seconds": step.get("timeout_seconds"),
                "max_retries": step.get("max_retries"),
            }
            for step in (run.pipeline_snapshot or [])
        ],
    }
