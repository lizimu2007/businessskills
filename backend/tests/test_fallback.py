"""DeepSeek fallback, critical failure and non-critical degradation."""
from __future__ import annotations

from app.agents.llm import DeepSeekLLM, LLMError, LLMResult, estimate_cost
from app.agents.registry import registry
from app.config import settings as env_settings
from app.models import AgentDefinition, StepRun, TaskRun
from app.orchestrator.engine import create_run, execute_run_sync, product_snapshot, user_snapshot
from app.settings_store import get_settings


def _context(db) -> dict:
    from app.models import Product, UserProfile

    user = db.get(UserProfile, "u001")
    product = db.get(Product, "p001")
    return {
        "user": user_snapshot(user),
        "product": product_snapshot(product),
        "goal": {"key": "free_form", "name": "自由组合任务"},
        "params": {"channel": "小红书", "tone": "真诚种草", "budget": 5000, "copies_count": 3},
        "channel": "小红书",
        "tone": "真诚种草",
        "budget": 5000,
        "copies_count": 3,
        "prior_steps": {},
        "step_labels": {},
    }


def _custom_agent(db, key: str, failure: str, timeout: int = 2) -> AgentDefinition:
    agent = AgentDefinition(
        key=key,
        name=f"测试-{key}",
        version=1,
        description="故障注入测试智能体",
        category="测试",
        enabled=True,
        is_builtin=False,
        handler_key="generic",
        input_schema={"type": "object", "properties": {}, "additionalProperties": True},
        output_schema={
            "type": "object",
            "required": ["summary"],
            "properties": {"summary": {"type": "string"}},
        },
        system_prompt="只输出 JSON",
        prompt_template="请基于输入输出 JSON：{{ input }}",
        simulate_failure=failure,
        timeout_seconds=timeout,
        max_retries=0,
    )
    db.add(agent)
    db.commit()
    return agent


def test_deepseek_without_key_falls_back_explicitly(db, monkeypatch):
    monkeypatch.setattr(env_settings, "DEEPSEEK_API_KEY", "")
    agent = db.query(AgentDefinition).filter(AgentDefinition.key == "user_portrait").one()
    settings = get_settings(db)
    settings["model_mode"] = "deepseek"
    settings["mock_latency_ms"] = 0
    result = registry.execute(agent, _context(db), settings=settings)
    assert result.ok
    assert result.provider == "mock"
    assert result.fallback is True
    assert "DEEPSEEK_API_KEY" in result.fallback_reason
    assert any("降级" in log["message"] for log in result.logs)


def test_deepseek_api_failure_falls_back(db, monkeypatch):
    monkeypatch.setattr(env_settings, "DEEPSEEK_API_KEY", "test-key-not-real")
    monkeypatch.setattr(env_settings, "DEEPSEEK_BASE_URL", "http://127.0.0.1:9")

    def boom(self, **kwargs):
        raise LLMError("connection refused by test")

    monkeypatch.setattr(DeepSeekLLM, "generate", boom)
    agent = db.query(AgentDefinition).filter(AgentDefinition.key == "user_portrait").one()
    settings = get_settings(db)
    settings["model_mode"] = "deepseek"
    settings["mock_latency_ms"] = 0
    result = registry.execute(agent, _context(db), settings=settings)
    assert result.ok
    assert result.provider == "mock"
    assert result.fallback is True
    assert "connection refused" in result.fallback_reason
    assert result.data["persona_name"]


def test_deepseek_invalid_schema_falls_back_to_mock(db, monkeypatch):
    monkeypatch.setattr(env_settings, "DEEPSEEK_API_KEY", "test-key-not-real")

    def invalid(self, **kwargs):
        return LLMResult(
            data={"unexpected": "shape"},
            raw_text='{"unexpected":"shape"}',
            provider="deepseek",
            model="deepseek-chat",
            tokens=100,
            prompt_tokens=50,
            completion_tokens=50,
            cost=estimate_cost(50, 50),
            latency_ms=1,
            logs=["fake deepseek response"],
        )

    monkeypatch.setattr(DeepSeekLLM, "generate", invalid)
    agent = db.query(AgentDefinition).filter(AgentDefinition.key == "user_portrait").one()
    settings = get_settings(db)
    settings["model_mode"] = "deepseek"
    settings["mock_latency_ms"] = 0
    result = registry.execute(agent, _context(db), settings=settings)
    assert result.ok
    assert result.schema_valid is True
    assert result.fallback is True
    assert result.provider == "mock"
    assert "Schema" in result.fallback_reason


def test_saved_settings_key_reaches_provider(db, monkeypatch):
    from app.settings_store import get_settings as load_settings, save_settings

    save_settings(db, {"deepseek_api_key": "sk-db-secret-1234", "model_mode": "deepseek"})
    seen: dict[str, str] = {}

    def fake(self, **kwargs):
        seen["key"] = self.api_key
        raise LLMError("stop after capturing key")

    monkeypatch.setattr(DeepSeekLLM, "generate", fake)
    agent = db.query(AgentDefinition).filter(AgentDefinition.key == "user_portrait").one()
    settings = load_settings(db)
    settings["mock_latency_ms"] = 0
    assert settings["deepseek_configured"] is True
    assert settings["deepseek_key_source"] == "settings"
    assert "sk-db-secret-1234" not in str(settings.get("deepseek_api_key_hint"))
    result = registry.execute(agent, _context(db), settings=settings)
    assert result.ok and result.fallback
    assert seen["key"] == "sk-db-secret-1234"
    assert "DeepSeek" in result.fallback_reason


def test_critical_failure_marks_run_failed_without_fake_success(db):
    agent = _custom_agent(db, "fail_critical_agent", "error")
    run = create_run(
        db,
        {
            "goal_key": "free_form",
            "user_id": "u001",
            "product_id": "p001",
            "channel": "小红书",
            "copies_count": 2,
            "pipeline": [
                {"agent_key": "user_portrait", "critical": True},
                {"agent_key": agent.key, "critical": True, "timeout_seconds": 2},
                {"agent_key": "quality_review", "critical": True},
            ],
        },
    )
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    steps = db.query(StepRun).filter(StepRun.run_id == run.id).order_by(StepRun.step_index).all()

    assert run.status == "failed"
    assert run.error_message and "关键步骤" in run.error_message
    assert steps[0].status == "success"
    assert steps[1].status == "failed"
    assert steps[2].status == "pending"
    assert run.progress < 100
    assert run.score_total is not None
    # Stability is low because of failure + pending steps.
    from app.models import MetricRecord

    stability_record = (
        db.query(MetricRecord)
        .filter(MetricRecord.run_id == run.id, MetricRecord.key == "stability")
        .one()
    )
    assert stability_record.score < 60


def test_noncritical_failure_degrades_and_continues(db):
    agent = _custom_agent(db, "fail_optional_agent", "error")
    run = create_run(
        db,
        {
            "goal_key": "free_form",
            "user_id": "u001",
            "product_id": "p001",
            "channel": "小红书",
            "copies_count": 2,
            "pipeline": [
                {"agent_key": "user_portrait", "critical": True},
                {"agent_key": agent.key, "critical": False, "timeout_seconds": 2},
                {"agent_key": "quality_review", "critical": True},
            ],
        },
    )
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    steps = db.query(StepRun).filter(StepRun.run_id == run.id).order_by(StepRun.step_index).all()

    assert run.status == "degraded"
    assert steps[1].status == "degraded"
    assert steps[1].degraded is True
    assert steps[1].output.get("_degraded") is True
    assert "降级占位" in steps[1].output.get("_notice", "")
    assert steps[2].status == "success"
    assert run.degraded_steps == 1
    assert run.score_total is not None


def test_timeout_is_enforced_at_step_level(db):
    agent = _custom_agent(db, "timeout_agent", "timeout", timeout=1)
    run = create_run(
        db,
        {
            "goal_key": "free_form",
            "user_id": "u001",
            "product_id": "p001",
            "pipeline": [
                {"agent_key": "user_portrait", "critical": True},
                {"agent_key": agent.key, "critical": False, "timeout_seconds": 1},
            ],
        },
    )
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    steps = db.query(StepRun).filter(StepRun.run_id == run.id).order_by(StepRun.step_index).all()
    assert run.status == "degraded"
    assert steps[1].status == "degraded"
    assert "超时" in steps[1].error
    assert steps[1].latency_ms >= 1000
