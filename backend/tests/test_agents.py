"""Agent registry, deterministic Mock LLM, schema validation and versioning."""
from __future__ import annotations

from app.agents.builtin import BUILTIN_AGENTS
from app.agents.registry import registry
from app.agents.validation import check_schema, validate_instance
from app.models import AgentDefinition
from app.orchestrator.engine import (
    audience_stats,
    catalog_candidates,
    product_snapshot,
    user_snapshot,
)
from app.settings_store import get_settings


def _context(db, user_id: str = "u001", product_id: str = "p001") -> dict:
    from app.models import Product, UserProfile

    user = db.get(UserProfile, user_id)
    product = db.get(Product, product_id)
    return {
        "user": user_snapshot(user),
        "product": product_snapshot(product),
        "goal": {"key": "new_launch", "name": "新品上市营销", "deliverables": []},
        "params": {
            "channel": "小红书",
            "tone": "真诚种草",
            "budget": 5000,
            "compute_budget": 0.05,
            "copies_count": 5,
        },
        "channel": "小红书",
        "tone": "真诚种草",
        "budget": 5000,
        "copies_count": 5,
        "audience_stats": audience_stats(db, product),
        "catalog_candidates": catalog_candidates(db, product),
        "prior_steps": {},
        "step_labels": {},
    }


def _settings(db) -> dict:
    settings = get_settings(db)
    settings["mock_latency_ms"] = 0
    settings["model_mode"] = "mock"
    return settings


def test_builtin_registry_complete():
    assert len(BUILTIN_AGENTS) == 11
    keys = {spec["key"] for spec in BUILTIN_AGENTS}
    assert {
        "user_portrait",
        "selling_points",
        "audience_segments",
        "recommendation",
        "marketing_copy",
        "promo_strategy",
        "campaign_plan",
        "review_insights",
        "service_scripts",
        "compliance_check",
        "quality_review",
    } == keys
    for spec in BUILTIN_AGENTS:
        assert registry.has_purpose(spec["handler_key"])
        assert validate_instance({}, spec["output_schema"]), "空对象应被必填 Schema 拒绝"
        assert not check_schema(spec["input_schema"])
        assert not check_schema(spec["output_schema"])


def test_mock_is_deterministic_and_input_sensitive(db):
    agent = db.query(AgentDefinition).filter(AgentDefinition.key == "user_portrait").one()
    settings = _settings(db)
    first = registry.execute(agent, _context(db, "u001"), settings=settings)
    second = registry.execute(agent, _context(db, "u001"), settings=settings)
    other = registry.execute(agent, _context(db, "u002", "p005"), settings=settings)

    assert first.ok and second.ok and other.ok
    assert first.provider == "mock" and not first.fallback
    assert first.data == second.data, "相同输入必须产生完全相同的 Mock 结果"
    assert first.data["persona_summary"] != other.data["persona_summary"]
    assert first.data["persona_name"] != other.data["persona_name"]
    assert "evidence" in first.data and first.data["evidence"]


def test_custom_agent_schema_validation_and_fault_injection(db):
    agent = AgentDefinition(
        key="schema_check_agent",
        name="结构检查智能体",
        version=1,
        description="测试用",
        category="测试",
        enabled=True,
        is_builtin=False,
        handler_key="generic",
        input_schema={"type": "object", "properties": {}, "additionalProperties": True},
        output_schema={
            "type": "object",
            "required": ["summary", "score"],
            "properties": {
                "summary": {"type": "string"},
                "score": {"type": "number", "minimum": 0, "maximum": 100},
            },
            "additionalProperties": False,
        },
        system_prompt="只输出 JSON",
        prompt_template="{{ project }}",
        simulate_failure="invalid_schema",
    )
    db.add(agent)
    db.commit()
    result = registry.execute(agent, {"project": "渠道检查"}, settings=_settings(db))
    assert not result.ok
    assert result.schema_valid is False
    assert any("schema" in error.lower() or "required" in error.lower() for error in result.schema_errors)
    assert any("故障注入" in log["message"] for log in result.logs)


def test_agent_crud_and_versioning(client):
    payload = {
        "name": "渠道适配检查",
        "description": "检查文案是否符合渠道规范",
        "output_schema": {
            "type": "object",
            "required": ["summary", "tips"],
            "properties": {
                "summary": {"type": "string"},
                "tips": {"type": "array", "items": {"type": "string"}},
            },
        },
        "prompt_template": "请检查 {{ channel }} 渠道文案：{{ json:product }}",
    }
    created = client.post("/api/agents", json=payload)
    assert created.status_code == 201, created.text
    agent = created.json()
    assert agent["is_builtin"] is False and agent["version"] == 1

    update = client.put(
        f"/api/agents/{agent['id']}",
        json={"description": "更新后的说明", "version_note": "补充渠道规则", "temperature": 0.2},
    )
    assert update.status_code == 200
    assert update.json()["version"] == 2
    assert update.json()["temperature"] == 0.2

    versions = client.get(f"/api/agents/{agent['id']}/versions")
    assert versions.status_code == 200
    assert {item["version"] for item in versions.json()} == {1, 2}

    tested = client.post(f"/api/agents/{agent['id']}/test", json={"input": {"channel": "抖音"}})
    assert tested.status_code == 200
    body = tested.json()
    assert body["ok"] is True, body
    assert body["provider"] == "mock"
    assert set(body["output"].keys()) >= {"summary", "tips"}

    cloned = client.post(f"/api/agents/{agent['id']}/clone")
    assert cloned.status_code == 201
    assert cloned.json()["key"] != agent["key"]
    assert cloned.json()["is_builtin"] is False

    builtin = client.get("/api/agents").json()[0]
    builtin_detail = client.get(f"/api/agents/{builtin['id']}").json()
    forbidden = client.delete(f"/api/agents/{builtin['id']}")
    assert forbidden.status_code == 403
    disabled = client.patch(f"/api/agents/{builtin['id']}", json={"enabled": False})
    assert disabled.status_code == 200 and disabled.json()["enabled"] is False
    client.patch(f"/api/agents/{builtin['id']}", json={"enabled": True})

    deleted = client.delete(f"/api/agents/{agent['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/agents/{agent['id']}").status_code == 404
    assert builtin_detail["is_builtin"] is True
