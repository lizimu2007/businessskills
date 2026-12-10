"""Pydantic schemas: request validation and stable API contracts."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

WEIGHT_KEYS = [
    "goal_completion",
    "marketing_quality",
    "personalization",
    "diversity",
    "compliance",
    "efficiency",
    "stability",
    "cost_control",
]

DEFAULT_WEIGHTS: dict[str, float] = {
    "goal_completion": 0.20,
    "marketing_quality": 0.20,
    "personalization": 0.15,
    "diversity": 0.10,
    "compliance": 0.10,
    "efficiency": 0.10,
    "stability": 0.10,
    "cost_control": 0.05,
}

FAILURE_MODES = {"none", "error", "timeout", "invalid_schema"}
MODEL_MODES = {"inherit", "mock", "deepseek"}


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ---------------------------------------------------------------- users
class UserProfileOut(ORMBase):
    id: str
    name_masked: str
    gender: str
    age: int
    city: str
    city_tier: str
    lifecycle_stage: str
    preferred_categories: list[str]
    price_band: str
    activity_score: int
    orders_count: int
    total_spend: float
    avg_order_value: float
    last_active_days: int
    tags: list[str]
    demographics: dict[str, Any]
    behavior_summary: str
    orders: list[dict[str, Any]]
    reviews: list[dict[str, Any]]
    phone_masked: str
    email_masked: str
    consent_marketing: bool
    created_at: int


class UserListOut(BaseModel):
    items: list[UserProfileOut]
    total: int
    limit: int
    offset: int


class UserUpsert(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    gender: str = "未知"
    age: int = Field(default=30, ge=16, le=90)
    city: str = Field(default="", max_length=32)
    city_tier: str = "二线"
    lifecycle_stage: str = "活跃"
    preferred_categories: list[str] = []
    price_band: str = "中"
    activity_score: int = Field(default=60, ge=0, le=100)
    orders_count: int = Field(default=0, ge=0)
    total_spend: float = Field(default=0, ge=0)
    avg_order_value: float = Field(default=0, ge=0)
    last_active_days: int = Field(default=1, ge=0)
    tags: list[str] = []
    demographics: dict[str, Any] = {}
    behavior_summary: str = ""
    orders: list[dict[str, Any]] = []
    reviews: list[dict[str, Any]] = []
    phone: str = ""
    email: str = ""
    consent_marketing: bool = True


class ImportPayload(BaseModel):
    items: list[dict[str, Any]]
    dry_run: bool = False


class ImportResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str]
    preview: list[dict[str, Any]]


# ---------------------------------------------------------------- products
class ProductOut(ORMBase):
    id: str
    title: str
    brand: str
    category: str
    sub_category: str
    sku: str
    price: float
    original_price: float
    cost: float | None
    stock: int
    rating: float
    review_count: int
    selling_points: list[str]
    attributes: dict[str, Any]
    target_audience: list[str]
    comment_summary: str
    review_samples: list[dict[str, Any]]
    accent: str
    created_at: int


class ProductListOut(BaseModel):
    items: list[ProductOut]
    total: int
    limit: int
    offset: int


class ProductUpsert(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    brand: str = ""
    category: str = ""
    sub_category: str = ""
    sku: str = ""
    price: float = Field(default=0, ge=0)
    original_price: float = Field(default=0, ge=0)
    cost: float | None = Field(default=None, ge=0)
    stock: int = Field(default=0, ge=0)
    rating: float = Field(default=4.8, ge=0, le=5)
    review_count: int = Field(default=0, ge=0)
    selling_points: list[str] = []
    attributes: dict[str, Any] = {}
    target_audience: list[str] = []
    comment_summary: str = ""
    review_samples: list[dict[str, Any]] = []
    accent: str = "#C2410C"


# ---------------------------------------------------------------- agents
class AgentOut(ORMBase):
    id: str
    key: str
    name: str
    version: int
    description: str
    category: str
    enabled: bool
    is_builtin: bool
    handler_key: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    system_prompt: str
    prompt_template: str
    model_mode: str
    temperature: float
    timeout_seconds: int
    max_retries: int
    tools: list[str]
    owner_note: str
    simulate_failure: str
    created_at: int
    updated_at: int


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    key: str | None = Field(default=None, max_length=64)
    description: str = ""
    category: str = "自定义"
    input_schema: dict[str, Any] = {"type": "object", "properties": {}}
    output_schema: dict[str, Any] = {"type": "object", "properties": {}}
    system_prompt: str = "你是一名严谨的电商营销智能体，只输出 JSON。"
    prompt_template: str = "请基于以下输入完成任务：\n{{ input }}\n只输出 JSON。"
    model_mode: Literal["inherit", "mock", "deepseek"] = "inherit"
    temperature: float = Field(default=0.4, ge=0, le=2)
    timeout_seconds: int = Field(default=20, ge=1, le=120)
    max_retries: int = Field(default=1, ge=0, le=5)
    tools: list[str] = []
    owner_note: str = ""
    enabled: bool = True
    simulate_failure: Literal["none", "error", "timeout", "invalid_schema"] = "none"


class AgentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = None
    category: str | None = None
    input_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None
    system_prompt: str | None = None
    prompt_template: str | None = None
    model_mode: Literal["inherit", "mock", "deepseek"] | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    max_retries: int | None = Field(default=None, ge=0, le=5)
    tools: list[str] | None = None
    owner_note: str | None = None
    enabled: bool | None = None
    simulate_failure: Literal["none", "error", "timeout", "invalid_schema"] | None = None
    version_note: str = ""


class AgentVersionOut(ORMBase):
    id: str
    agent_id: str
    version: int
    snapshot: dict[str, Any]
    note: str
    created_at: int


class AgentTestRequest(BaseModel):
    input: dict[str, Any] = {}
    mode: Literal["inherit", "mock", "deepseek"] = "inherit"


class AgentTestResponse(BaseModel):
    ok: bool
    provider: str
    model: str
    fallback: bool
    fallback_reason: str
    latency_ms: int
    tokens: int
    cost: float
    output: dict[str, Any]
    schema_valid: bool
    schema_errors: list[str]
    logs: list[dict[str, Any]]
    error: str = ""


# ---------------------------------------------------------------- goals
class PipelineStepIn(BaseModel):
    agent_key: str
    label: str | None = None
    critical: bool = True
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    max_retries: int | None = Field(default=None, ge=0, le=5)

    @field_validator("label")
    @classmethod
    def _trim(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class GoalOut(ORMBase):
    id: str
    key: str
    name: str
    description: str
    purpose: str
    icon: str
    default_pipeline: list[dict[str, Any]]
    required_inputs: list[str]
    deliverables: list[str]
    weight_template: dict[str, float]
    is_builtin: bool
    created_at: int


class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    key: str | None = None
    description: str = ""
    purpose: str = ""
    icon: str = "sparkles"
    default_pipeline: list[PipelineStepIn] = []
    required_inputs: list[str] = ["user", "product"]
    deliverables: list[str] = []
    weight_template: dict[str, float] = DEFAULT_WEIGHTS


# ---------------------------------------------------------------- runs
class RunCreate(BaseModel):
    goal_key: str
    user_id: str
    product_id: str
    channel: str = "小红书"
    tone: str = "真诚种草"
    budget: float = Field(default=5000, ge=0)
    compute_budget: float = Field(default=0.05, ge=0)
    copies_count: int = Field(default=5, ge=1, le=12)
    pipeline: list[PipelineStepIn] | None = None
    weights: dict[str, float] | None = None

    @model_validator(mode="after")
    def _weights_valid(self):
        if self.weights is not None:
            normalized = normalize_weights(self.weights)
            if not normalized:
                raise ValueError("权重必须包含至少一个正数")
            self.weights = normalized
        return self


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Keep the 8 canonical keys, drop invalid/negative values, normalise to sum=1."""
    base = {key: 0.0 for key in WEIGHT_KEYS}
    if weights:
        for key in WEIGHT_KEYS:
            value = weights.get(key, 0)
            if isinstance(value, (int, float)) and value > 0:
                base[key] = float(value)
    else:
        base.update(DEFAULT_WEIGHTS)
    total = sum(base.values())
    if total <= 0:
        return {}
    return {key: round(value / total, 6) for key, value in base.items()}


class StepOut(ORMBase):
    id: str
    run_id: str
    step_index: int
    step_key: str
    agent_id: str | None
    agent_key: str
    agent_name: str
    agent_version: int
    label: str
    critical: bool
    status: str
    progress: int
    attempts: int
    max_retries: int
    started_at: int | None
    finished_at: int | None
    latency_ms: int
    tokens: int
    cost: float
    input_snapshot: dict[str, Any]
    output: dict[str, Any]
    prompt_preview: str
    logs: list[dict[str, Any]]
    error: str
    degraded: bool
    fallback_reason: str
    model_used: str
    created_at: int


class RunOut(ORMBase):
    id: str
    goal_key: str
    goal_name: str
    status: str
    progress: int
    input_snapshot: dict[str, Any]
    pipeline_snapshot: list[dict[str, Any]]
    weights: dict[str, float]
    user_id: str | None
    product_id: str | None
    channel: str
    tone: str
    budget: float
    compute_budget: float
    copies_count: int
    model_mode_requested: str
    model_mode_used: str
    started_at: int | None
    finished_at: int | None
    total_latency_ms: int
    total_tokens: int
    total_cost: float
    score_total: float | None
    degraded_steps: int
    failed_steps: int
    error_message: str
    created_at: int


class MetricOut(ORMBase):
    id: str
    run_id: str
    step_id: str | None
    scope: str
    key: str
    label: str
    score: float
    weight: float
    formula: str
    inputs: dict[str, Any]
    deductions: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    created_at: int


class ScoreCardOut(ORMBase):
    id: str
    run_id: str
    step_id: str | None
    scope: str
    total: float
    grade: str
    weights: dict[str, float]
    components: list[dict[str, Any]]
    formula_version: str
    explanation: str
    created_at: int


class RunDetailOut(RunOut):
    steps: list[StepOut]
    scorecard: ScoreCardOut | None = None
    metrics: list[MetricOut] = []


class RunListOut(BaseModel):
    items: list[RunOut]
    total: int
    limit: int
    offset: int


class StepListOut(BaseModel):
    items: list[StepOut]
    scorecards: list[ScoreCardOut] = []


class ScoreResponse(BaseModel):
    scorecard: ScoreCardOut | None
    metrics: list[MetricOut]
    step_cards: list[ScoreCardOut]
    formula_version: str = "v1.0"


class ScoreRecomputeRequest(BaseModel):
    weights: dict[str, float]

    @field_validator("weights")
    @classmethod
    def _non_empty(cls, value: dict[str, float]) -> dict[str, float]:
        if not value:
            raise ValueError("weights 不能为空")
        return value


class RunCompareOut(BaseModel):
    base: RunDetailOut
    target: RunDetailOut
    component_diff: list[dict[str, Any]]
    total_diff: float
    step_latency_diff: list[dict[str, Any]]


# ---------------------------------------------------------------- settings
class SettingsOut(BaseModel):
    model_mode: Literal["mock", "deepseek"]
    deepseek_model: str
    deepseek_base_url: str
    deepseek_configured: bool
    deepseek_api_key_set: bool = False
    deepseek_api_key_hint: str = ""
    deepseek_key_source: Literal["env", "settings", "none"] = "none"
    temperature: float
    mock_latency_ms: int
    default_budget: float
    default_compute_budget: float
    latency_budget_ms: int
    weights: dict[str, float]
    compliance_words: list[str]
    absolute_words: list[str]
    channels: list[str]
    tones: list[str]
    updated_at: int | None = None


class SettingsUpdate(BaseModel):
    model_mode: Literal["mock", "deepseek"] | None = None
    deepseek_model: str | None = None
    deepseek_base_url: str | None = None
    deepseek_api_key: str | None = Field(default=None, max_length=512)
    temperature: float | None = Field(default=None, ge=0, le=2)
    mock_latency_ms: int | None = Field(default=None, ge=0, le=5000)
    default_budget: float | None = Field(default=None, ge=0)
    default_compute_budget: float | None = Field(default=None, ge=0)
    latency_budget_ms: int | None = Field(default=None, ge=1000, le=600000)
    weights: dict[str, float] | None = None
    compliance_words: list[str] | None = None
    absolute_words: list[str] | None = None


class DeepSeekTestRequest(BaseModel):
    api_key: str | None = Field(default=None, max_length=512)
    base_url: str | None = None
    model: str | None = None


class DeepSeekTestResponse(BaseModel):
    ok: bool
    model: str
    latency_ms: int
    message: str



class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    time: int
    database: str
    model_mode: str
    deepseek_configured: bool
    counts: dict[str, int]
