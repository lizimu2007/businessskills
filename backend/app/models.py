"""Domain models for the simulated AI commerce platform.

All timestamps are Unix epoch milliseconds (integers) so that API payloads are
timezone unambiguous in every browser.
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def now_ms() -> int:
    return int(time.time() * 1000)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("u"))
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    name_masked: Mapped[str] = mapped_column(String(64), nullable=False)
    gender: Mapped[str] = mapped_column(String(16), default="未知")
    age: Mapped[int] = mapped_column(Integer, default=30)
    city: Mapped[str] = mapped_column(String(32), default="")
    city_tier: Mapped[str] = mapped_column(String(16), default="二线")
    lifecycle_stage: Mapped[str] = mapped_column(String(16), default="活跃")
    preferred_categories: Mapped[list] = mapped_column(JSON, default=list)
    price_band: Mapped[str] = mapped_column(String(16), default="中")
    activity_score: Mapped[int] = mapped_column(Integer, default=50)
    orders_count: Mapped[int] = mapped_column(Integer, default=0)
    total_spend: Mapped[float] = mapped_column(Float, default=0.0)
    avg_order_value: Mapped[float] = mapped_column(Float, default=0.0)
    last_active_days: Mapped[int] = mapped_column(Integer, default=1)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    demographics: Mapped[dict] = mapped_column(JSON, default=dict)
    behavior_summary: Mapped[str] = mapped_column(Text, default="")
    orders: Mapped[list] = mapped_column(JSON, default=list)
    reviews: Mapped[list] = mapped_column(JSON, default=list)
    phone_masked: Mapped[str] = mapped_column(String(32), default="")
    email_masked: Mapped[str] = mapped_column(String(64), default="")
    consent_marketing: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("p"))
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    brand: Mapped[str] = mapped_column(String(64), default="")
    category: Mapped[str] = mapped_column(String(32), default="", index=True)
    sub_category: Mapped[str] = mapped_column(String(32), default="")
    sku: Mapped[str] = mapped_column(String(32), default="")
    price: Mapped[float] = mapped_column(Float, default=0.0)
    original_price: Mapped[float] = mapped_column(Float, default=0.0)
    cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    rating: Mapped[float] = mapped_column(Float, default=4.8)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    selling_points: Mapped[list] = mapped_column(JSON, default=list)
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)
    target_audience: Mapped[list] = mapped_column(JSON, default=list)
    comment_summary: Mapped[str] = mapped_column(Text, default="")
    review_samples: Mapped[list] = mapped_column(JSON, default=list)
    accent: Mapped[str] = mapped_column(String(16), default="#C2410C")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)


class AgentDefinition(Base):
    __tablename__ = "agent_definitions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("ag"))
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(32), default="自定义")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False)
    handler_key: Mapped[str] = mapped_column(String(64), default="generic")
    input_schema: Mapped[dict] = mapped_column(JSON, default=dict)
    output_schema: Mapped[dict] = mapped_column(JSON, default=dict)
    system_prompt: Mapped[str] = mapped_column(Text, default="")
    prompt_template: Mapped[str] = mapped_column(Text, default="")
    model_mode: Mapped[str] = mapped_column(String(16), default="inherit")  # inherit|mock|deepseek
    temperature: Mapped[float] = mapped_column(Float, default=0.4)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=20)
    max_retries: Mapped[int] = mapped_column(Integer, default=1)
    tools: Mapped[list] = mapped_column(JSON, default=list)
    owner_note: Mapped[str] = mapped_column(Text, default="")
    # Deliberate fault injection for the simulated environment (none|error|timeout|invalid_schema)
    simulate_failure: Mapped[str] = mapped_column(String(24), default="none")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)
    updated_at: Mapped[int] = mapped_column(Integer, default=now_ms)

    versions: Mapped[list["AgentVersion"]] = relationship(
        back_populates="agent", cascade="all, delete-orphan", order_by="AgentVersion.version.desc()"
    )


class AgentVersion(Base):
    __tablename__ = "agent_versions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("agv"))
    agent_id: Mapped[str] = mapped_column(String(32), ForeignKey("agent_definitions.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(Integer, default=1)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)

    agent: Mapped[AgentDefinition] = relationship(back_populates="versions")


class GoalTemplate(Base):
    __tablename__ = "goal_templates"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("goal"))
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    purpose: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(32), default="sparkles")
    default_pipeline: Mapped[list] = mapped_column(JSON, default=list)
    required_inputs: Mapped[list] = mapped_column(JSON, default=list)
    deliverables: Mapped[list] = mapped_column(JSON, default=list)
    weight_template: Mapped[dict] = mapped_column(JSON, default=dict)
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)


class TaskRun(Base):
    __tablename__ = "task_runs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("run"))
    goal_key: Mapped[str] = mapped_column(String(64), default="free_form", index=True)
    goal_name: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    pipeline_snapshot: Mapped[list] = mapped_column(JSON, default=list)
    weights: Mapped[dict] = mapped_column(JSON, default=dict)
    user_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    product_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    channel: Mapped[str] = mapped_column(String(32), default="小红书")
    tone: Mapped[str] = mapped_column(String(32), default="真诚种草")
    budget: Mapped[float] = mapped_column(Float, default=5000.0)
    compute_budget: Mapped[float] = mapped_column(Float, default=0.05)
    copies_count: Mapped[int] = mapped_column(Integer, default=5)
    model_mode_requested: Mapped[str] = mapped_column(String(16), default="mock")
    model_mode_used: Mapped[str] = mapped_column(String(16), default="mock")
    started_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    finished_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_cost: Mapped[float] = mapped_column(Float, default=0.0)
    score_total: Mapped[float | None] = mapped_column(Float, nullable=True)
    degraded_steps: Mapped[int] = mapped_column(Integer, default=0)
    failed_steps: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms, index=True)

    steps: Mapped[list["StepRun"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="StepRun.step_index"
    )
    scorecards: Mapped[list["ScoreCard"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class StepRun(Base):
    __tablename__ = "step_runs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("step"))
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("task_runs.id", ondelete="CASCADE"), index=True)
    step_index: Mapped[int] = mapped_column(Integer, default=0)
    step_key: Mapped[str] = mapped_column(String(64), default="")
    agent_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    agent_key: Mapped[str] = mapped_column(String(64), default="")
    agent_name: Mapped[str] = mapped_column(String(64), default="")
    agent_version: Mapped[int] = mapped_column(Integer, default=1)
    label: Mapped[str] = mapped_column(String(64), default="")
    critical: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    finished_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    prompt_preview: Mapped[str] = mapped_column(Text, default="")
    logs: Mapped[list] = mapped_column(JSON, default=list)
    error: Mapped[str] = mapped_column(Text, default="")
    degraded: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback_reason: Mapped[str] = mapped_column(Text, default="")
    model_used: Mapped[str] = mapped_column(String(32), default="")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)

    run: Mapped[TaskRun] = relationship(back_populates="steps")


class MetricRecord(Base):
    __tablename__ = "metric_records"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("m"))
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("task_runs.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    scope: Mapped[str] = mapped_column(String(16), default="task")
    key: Mapped[str] = mapped_column(String(64), default="")
    label: Mapped[str] = mapped_column(String(64), default="")
    score: Mapped[float] = mapped_column(Float, default=0.0)
    weight: Mapped[float] = mapped_column(Float, default=0.0)
    formula: Mapped[str] = mapped_column(Text, default="")
    inputs: Mapped[dict] = mapped_column(JSON, default=dict)
    deductions: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)

    __table_args__ = (Index("ix_metric_run_scope", "run_id", "scope"),)


class ScoreCard(Base):
    __tablename__ = "score_cards"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("sc"))
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("task_runs.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    scope: Mapped[str] = mapped_column(String(16), default="task")
    total: Mapped[float] = mapped_column(Float, default=0.0)
    grade: Mapped[str] = mapped_column(String(8), default="C")
    weights: Mapped[dict] = mapped_column(JSON, default=dict)
    components: Mapped[list] = mapped_column(JSON, default=list)
    formula_version: Mapped[str] = mapped_column(String(16), default="v1.0")
    explanation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)

    run: Mapped[TaskRun] = relationship(back_populates="scorecards")


class RunEvent(Base):
    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("task_runs.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(32), default="log")
    step_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    message: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[int] = mapped_column(Integer, default=now_ms)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, default=dict)
    updated_at: Mapped[int] = mapped_column(Integer, default=now_ms)
