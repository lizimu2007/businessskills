"""Shared API helpers."""
from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models import AgentDefinition, GoalTemplate, Product, TaskRun, UserProfile, now_ms


def get_or_404(db: Session, model, object_id: str, label: str):
    obj = db.get(model, object_id)
    if not obj:
        raise HTTPException(status_code=404, detail=f"{label}不存在：{object_id}")
    return obj


def mask_name(name: str) -> str:
    name = (name or "").strip()
    if not name:
        return "匿名用户"
    return name[0] + "**"


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 7:
        return "***"
    return f"{digits[:3]}****{digits[-4:]}"


def mask_email(email: str) -> str:
    email = (email or "").strip()
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    return f"{local[:1]}***@{domain}"


def slugify(value: str, prefix: str = "custom") -> str:
    value = (value or "").strip().lower()
    ascii_part = re.sub(r"[^a-z0-9]+", "_", value).strip("_")
    if not ascii_part or len(ascii_part) < 3:
        digest = hashlib.sha1((value or str(uuid.uuid4())).encode("utf-8")).hexdigest()[:8]
        ascii_part = f"{prefix}_{digest}"
    return ascii_part[:48]


def unique_agent_key(db: Session, base: str) -> str:
    key = base
    suffix = 2
    while db.query(AgentDefinition).filter(AgentDefinition.key == key).first():
        key = f"{base[:44]}_{suffix}"
        suffix += 1
    return key


def unique_goal_key(db: Session, base: str) -> str:
    key = base
    suffix = 2
    while db.query(GoalTemplate).filter(GoalTemplate.key == key).first():
        key = f"{base[:44]}_{suffix}"
        suffix += 1
    return key


def agent_snapshot(agent: AgentDefinition) -> dict[str, Any]:
    return {
        "key": agent.key,
        "name": agent.name,
        "version": agent.version,
        "description": agent.description,
        "category": agent.category,
        "system_prompt": agent.system_prompt,
        "prompt_template": agent.prompt_template,
        "input_schema": agent.input_schema,
        "output_schema": agent.output_schema,
        "model_mode": agent.model_mode,
        "temperature": agent.temperature,
        "timeout_seconds": agent.timeout_seconds,
        "max_retries": agent.max_retries,
        "tools": agent.tools,
        "owner_note": agent.owner_note,
        "enabled": agent.enabled,
        "simulate_failure": agent.simulate_failure,
        "snapshot_at": now_ms(),
    }


def run_summary_record(run: TaskRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "goal_key": run.goal_key,
        "goal_name": run.goal_name,
        "status": run.status,
        "progress": run.progress,
        "score_total": run.score_total,
        "channel": run.channel,
        "tone": run.tone,
        "model_mode_requested": run.model_mode_requested,
        "model_mode_used": run.model_mode_used,
        "degraded_steps": run.degraded_steps,
        "failed_steps": run.failed_steps,
        "total_latency_ms": run.total_latency_ms,
        "total_tokens": run.total_tokens,
        "total_cost": run.total_cost,
        "created_at": run.created_at,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
    }
