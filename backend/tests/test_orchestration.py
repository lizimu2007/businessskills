"""Pipeline orchestration, artifacts, persistence and progress."""
from __future__ import annotations

from app.database import SessionLocal
from app.models import MetricRecord, ScoreCard, StepRun, TaskRun
from app.orchestrator.engine import create_run, execute_run_sync


def _payload() -> dict:
    return {
        "goal_key": "new_launch",
        "user_id": "u001",
        "product_id": "p001",
        "channel": "小红书",
        "tone": "真诚种草",
        "budget": 5000,
        "compute_budget": 0.05,
        "copies_count": 5,
    }


def test_new_launch_pipeline_success_and_persistence(db):
    run = create_run(db, _payload())
    assert run.status == "pending"
    assert len(run.pipeline_snapshot) == 7
    assert run.progress == 0

    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    steps = db.query(StepRun).filter(StepRun.run_id == run.id).order_by(StepRun.step_index).all()

    assert run.status == "success", run.error_message
    assert run.progress == 100
    assert run.finished_at is not None
    assert run.score_total is not None and 0 <= run.score_total <= 100
    assert len(steps) == 7
    assert all(step.status == "success" for step in steps)
    assert all(step.progress == 100 for step in steps)
    assert all(step.output for step in steps)
    assert run.total_tokens > 0
    assert run.total_latency_ms >= 0
    assert run.model_mode_used == "mock"
    assert run.input_snapshot["user"]["name_masked"].endswith("**")
    assert "138" not in str(run.input_snapshot["user"].get("phone_masked", "")) or "****" in run.input_snapshot["user"]["phone_masked"]

    outputs = {step.agent_key: step.output for step in steps}
    assert outputs["user_portrait"]["persona_name"]
    assert len(outputs["marketing_copy"]["copies"]) == 5
    assert outputs["compliance_check"]["summary"]
    assert outputs["quality_review"]["verdict"] in {"pass", "revise"}

    # persistence: a brand-new session sees everything
    other = SessionLocal()
    try:
        persisted = other.get(TaskRun, run.id)
        assert persisted and persisted.score_total == run.score_total
        assert other.query(StepRun).filter(StepRun.run_id == run.id).count() == 7
        assert other.query(MetricRecord).filter(MetricRecord.run_id == run.id, MetricRecord.scope == "task").count() == 8
        assert other.query(ScoreCard).filter(ScoreCard.run_id == run.id, ScoreCard.scope == "task").count() == 1
        assert other.query(ScoreCard).filter(ScoreCard.run_id == run.id, ScoreCard.scope == "step").count() == 7
    finally:
        other.close()


def test_pipeline_respects_non_critical_switch(db):
    payload = _payload()
    payload["goal_key"] = "free_form"
    payload["pipeline"] = [
        {"agent_key": "user_portrait", "critical": True},
        {"agent_key": "marketing_copy", "critical": True},
    ]
    run = create_run(db, payload)
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    assert run.status == "success"
    assert len(run.pipeline_snapshot) == 2
    assert run.score_total is not None


def test_duplicate_agent_steps_get_unique_keys(db):
    payload = _payload()
    payload["goal_key"] = "free_form"
    payload["pipeline"] = [
        {"agent_key": "user_portrait"},
        {"agent_key": "marketing_copy"},
        {"agent_key": "user_portrait"},
    ]
    run = create_run(db, payload)
    keys = [step["step_key"] for step in run.pipeline_snapshot]
    assert len(set(keys)) == 3
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    run = db.get(TaskRun, run.id)
    assert run.status == "success"
