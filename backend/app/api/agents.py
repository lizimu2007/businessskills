from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from ..agents.base import AgentExecution
from ..agents.registry import registry
from ..agents.validation import check_schema
from ..database import get_db
from ..models import AgentDefinition, AgentVersion, GoalTemplate, Product, UserProfile, now_ms
from ..orchestrator.engine import audience_stats, catalog_candidates, product_snapshot, user_snapshot
from ..schemas import (
    AgentCreate,
    AgentOut,
    AgentTestRequest,
    AgentTestResponse,
    AgentUpdate,
    AgentVersionOut,
)
from ..settings_store import get_settings
from .common import agent_snapshot, get_or_404, slugify, unique_agent_key

router = APIRouter(prefix="/agents", tags=["agents"])


def _validate_schemas(input_schema: dict[str, Any], output_schema: dict[str, Any]) -> None:
    for label, schema in (("输入", input_schema), ("输出", output_schema)):
        problems = check_schema(schema)
        if problems:
            raise HTTPException(status_code=400, detail=f"{label} JSON Schema 非法：" + "；".join(problems))
    if (output_schema or {}).get("type") not in {"object", None}:
        raise HTTPException(status_code=400, detail="输出 JSON Schema 的顶层 type 必须为 object")


def build_test_context(db: Session, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    user = db.get(UserProfile, "u001") or db.query(UserProfile).first()
    product = db.get(Product, "p001") or db.query(Product).first()
    goal = db.query(GoalTemplate).first()
    base_user = (
        user_snapshot(user)
        if user
        else {
            "id": "u_sample",
            "name_masked": "样**",
            "gender": "女",
            "age": 28,
            "city": "上海",
            "city_tier": "一线",
            "lifecycle_stage": "活跃",
            "preferred_categories": ["美妆护肤"],
            "price_band": "中",
            "activity_score": 70,
            "orders_count": 3,
            "total_spend": 1200,
            "avg_order_value": 400,
            "last_active_days": 3,
            "tags": ["成分党", "通勤白领"],
            "demographics": {},
            "behavior_summary": "样例用户",
            "orders": [],
            "reviews": [],
            "consent_marketing": True,
        }
    )
    base_product = (
        product_snapshot(product)
        if product
        else {
            "id": "p_sample",
            "title": "样例商品",
            "brand": "样例",
            "category": "美妆护肤",
            "price": 199,
            "original_price": 259,
            "cost": 70,
            "rating": 4.8,
            "selling_points": ["温和配方", "可验证成分", "真实用户反馈"],
            "attributes": {"规格": "30ml"},
            "target_audience": ["成分党"],
            "comment_summary": "样例评论摘要",
            "review_samples": [],
        }
    )
    context: dict[str, Any] = {
        "user": base_user,
        "product": base_product,
        "goal": {
            "key": goal.key if goal else "free_form",
            "name": goal.name if goal else "自由组合任务",
            "description": goal.description if goal else "",
            "purpose": goal.purpose if goal else "",
        },
        "params": {"channel": "小红书", "tone": "真诚种草", "budget": 5000, "compute_budget": 0.05, "copies_count": 5},
        "channel": "小红书",
        "tone": "真诚种草",
        "budget": 5000,
        "copies_count": 5,
        "audience_stats": audience_stats(db, product) if product else {},
        "catalog_candidates": catalog_candidates(db, product) if product else [],
        "prior_steps": {},
        "step_labels": {},
        "absolute_words": get_settings(db).get("absolute_words", []),
        "compliance_words": get_settings(db).get("compliance_words", []),
    }
    if extra:
        for key, value in extra.items():
            if key in {"user", "product", "params", "goal"} and isinstance(value, dict):
                context[key] = {**context.get(key, {}), **value}
            else:
                context[key] = value
        if isinstance(extra.get("params"), dict):
            for alias in ("channel", "tone", "budget", "copies_count"):
                if alias in extra["params"]:
                    context[alias] = extra["params"][alias]
    return context


@router.get("", response_model=list[AgentOut], summary="智能体列表")
def list_agents(
    q: str | None = Query(default=None, max_length=64),
    category: str | None = None,
    enabled: bool | None = None,
    db: Session = Depends(get_db),
) -> list[AgentOut]:
    query = db.query(AgentDefinition)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                AgentDefinition.name.like(like),
                AgentDefinition.key.like(like),
                AgentDefinition.description.like(like),
                cast(AgentDefinition.tools, String).like(like),
            )
        )
    if category:
        query = query.filter(AgentDefinition.category == category)
    if enabled is not None:
        query = query.filter(AgentDefinition.enabled == enabled)
    agents = query.order_by(AgentDefinition.is_builtin.desc(), AgentDefinition.category.asc(), AgentDefinition.name.asc()).all()
    return [AgentOut.model_validate(agent) for agent in agents]


@router.get("/{agent_id}", response_model=AgentOut, summary="智能体详情")
def get_agent(agent_id: str, db: Session = Depends(get_db)) -> AgentOut:
    return AgentOut.model_validate(get_or_404(db, AgentDefinition, agent_id, "智能体"))


@router.post("", response_model=AgentOut, status_code=201, summary="创建自定义智能体")
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)) -> AgentOut:
    _validate_schemas(payload.input_schema, payload.output_schema)
    key = unique_agent_key(db, slugify(payload.key or payload.name, prefix="custom"))
    agent = AgentDefinition(
        key=key,
        name=payload.name.strip(),
        version=1,
        description=payload.description,
        category=payload.category or "自定义",
        enabled=payload.enabled,
        is_builtin=False,
        handler_key="generic",
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        system_prompt=payload.system_prompt,
        prompt_template=payload.prompt_template,
        model_mode=payload.model_mode,
        temperature=payload.temperature,
        timeout_seconds=payload.timeout_seconds,
        max_retries=payload.max_retries,
        tools=payload.tools,
        owner_note=payload.owner_note,
        simulate_failure=payload.simulate_failure,
    )
    db.add(agent)
    db.flush()
    db.add(AgentVersion(agent_id=agent.id, version=1, snapshot=agent_snapshot(agent), note="创建自定义智能体"))
    db.commit()
    db.refresh(agent)
    return AgentOut.model_validate(agent)


@router.put("/{agent_id}", response_model=AgentOut, summary="更新智能体（版本 +1）")
def update_agent(agent_id: str, payload: AgentUpdate, db: Session = Depends(get_db)) -> AgentOut:
    agent = get_or_404(db, AgentDefinition, agent_id, "智能体")
    changes = payload.model_dump(exclude_unset=True, exclude={"version_note"})
    if agent.is_builtin and any(key != "enabled" for key in changes):
        raise HTTPException(status_code=403, detail="平台预置智能体不可修改内容，请先复制为自定义智能体")
    input_schema = changes.get("input_schema", agent.input_schema)
    output_schema = changes.get("output_schema", agent.output_schema)
    _validate_schemas(input_schema, output_schema)
    version_bump = any(key != "enabled" for key in changes)
    for key, value in changes.items():
        if value is not None:
            setattr(agent, key, value)
    if version_bump:
        agent.version += 1
    agent.updated_at = now_ms()
    if version_bump:
        db.add(
            AgentVersion(
                agent_id=agent.id,
                version=agent.version,
                snapshot=agent_snapshot(agent),
                note=payload.version_note or f"更新到 v{agent.version}",
            )
        )
    db.commit()
    db.refresh(agent)
    return AgentOut.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentOut, summary="局部更新 / 启停智能体")
def patch_agent(agent_id: str, payload: AgentUpdate, db: Session = Depends(get_db)) -> AgentOut:
    return update_agent(agent_id, payload, db)


@router.delete("/{agent_id}", status_code=204, summary="删除自定义智能体")
def delete_agent(agent_id: str, db: Session = Depends(get_db)) -> None:
    agent = get_or_404(db, AgentDefinition, agent_id, "智能体")
    if agent.is_builtin:
        raise HTTPException(status_code=403, detail="平台预置智能体不可删除")
    db.delete(agent)
    db.commit()


@router.post("/{agent_id}/clone", response_model=AgentOut, status_code=201, summary="复制智能体")
def clone_agent(agent_id: str, db: Session = Depends(get_db)) -> AgentOut:
    source = get_or_404(db, AgentDefinition, agent_id, "智能体")
    key = unique_agent_key(db, slugify(f"{source.key}_copy", prefix="custom"))
    agent = AgentDefinition(
        key=key,
        name=f"{source.name}（副本）"[:64],
        version=1,
        description=source.description,
        category=source.category,
        enabled=True,
        is_builtin=False,
        handler_key=source.handler_key,
        input_schema=source.input_schema,
        output_schema=source.output_schema,
        system_prompt=source.system_prompt,
        prompt_template=source.prompt_template,
        model_mode=source.model_mode,
        temperature=source.temperature,
        timeout_seconds=source.timeout_seconds,
        max_retries=source.max_retries,
        tools=source.tools,
        owner_note=f"复制自 {source.name} v{source.version}",
        simulate_failure="none",
    )
    db.add(agent)
    db.flush()
    db.add(AgentVersion(agent_id=agent.id, version=1, snapshot=agent_snapshot(agent), note="复制创建"))
    db.commit()
    db.refresh(agent)
    return AgentOut.model_validate(agent)


@router.get("/{agent_id}/versions", response_model=list[AgentVersionOut], summary="智能体版本记录")
def agent_versions(agent_id: str, db: Session = Depends(get_db)) -> list[AgentVersionOut]:
    get_or_404(db, AgentDefinition, agent_id, "智能体")
    versions = (
        db.query(AgentVersion)
        .filter(AgentVersion.agent_id == agent_id)
        .order_by(AgentVersion.version.desc(), AgentVersion.created_at.desc())
        .all()
    )
    return [AgentVersionOut.model_validate(version) for version in versions]


@router.post("/{agent_id}/test", response_model=AgentTestResponse, summary="单独测试运行智能体")
def test_agent(agent_id: str, payload: AgentTestRequest, db: Session = Depends(get_db)) -> AgentTestResponse:
    agent = get_or_404(db, AgentDefinition, agent_id, "智能体")
    app_settings = get_settings(db)
    context = build_test_context(db, payload.input)
    mode = None if payload.mode == "inherit" else payload.mode
    timeout_seconds = max(1, min(120, agent.timeout_seconds or 20))
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix=f"test-{agent.key}")
    try:
        future = executor.submit(
            registry.execute,
            agent,
            context,
            settings={**app_settings, "model_mode": app_settings.get("model_mode", "mock")},
            mode_override=mode,
            timeout_override=timeout_seconds,
            latency_override=0,
        )
        try:
            execution: AgentExecution = future.result(timeout=timeout_seconds + 1)
        except FutureTimeoutError:
            execution = AgentExecution(
                ok=False,
                error=f"测试运行超时：超过 {timeout_seconds}s",
                logs=[{"ts": 0, "level": "error", "message": "测试运行超时"}],
            )
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    return AgentTestResponse(
        ok=execution.ok,
        provider=execution.provider,
        model=execution.model,
        fallback=execution.fallback,
        fallback_reason=execution.fallback_reason,
        latency_ms=execution.latency_ms,
        tokens=execution.tokens,
        cost=execution.cost,
        output=execution.data,
        schema_valid=execution.schema_valid,
        schema_errors=execution.schema_errors + execution.input_errors,
        logs=execution.logs,
        error=execution.error,
    )
