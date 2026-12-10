"""End-to-end API contract tests: CRUD, main flow, export, compare, rerun."""
from __future__ import annotations

import csv
import io
import time


def _run_payload(goal_key: str = "new_launch") -> dict:
    return {
        "goal_key": goal_key,
        "user_id": "u001",
        "product_id": "p001",
        "channel": "小红书",
        "tone": "真诚种草",
        "budget": 5000,
        "compute_budget": 0.05,
        "copies_count": 5,
    }


def test_health_seed_and_catalog(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["counts"]["users"] == 30
    assert body["counts"]["products"] == 20
    assert body["counts"]["agents"] == 11
    assert body["counts"]["goals"] == 7
    assert body["deepseek_configured"] is False
    assert body["model_mode"] == "mock"

    users = client.get("/api/users", params={"limit": 5}).json()
    assert users["total"] == 30
    assert len(users["items"]) == 5
    assert users["items"][0]["name_masked"].endswith("**")
    assert "phone" not in users["items"][0]
    assert "****" in users["items"][0]["phone_masked"]

    filtered = client.get("/api/users", params={"city_tier": "一线", "limit": 100}).json()
    assert filtered["total"] > 0
    assert all(item["city_tier"] == "一线" for item in filtered["items"])

    products = client.get("/api/products", params={"category": "美妆护肤", "limit": 100}).json()
    assert products["total"] >= 4
    assert all(item["category"] == "美妆护肤" for item in products["items"])

    goals = client.get("/api/goals").json()
    assert len(goals) == 7
    assert {goal["key"] for goal in goals} >= {"new_launch", "winback", "free_form"}

    assert client.get("/api/runs/run_missing").status_code == 404
    assert client.post("/api/users", json={"age": 20}).status_code == 422


def test_full_run_flow_export_recompute_compare(client):
    created = client.post("/api/runs", params={"execute": "sync"}, json=_run_payload())
    assert created.status_code == 202, created.text
    run = created.json()
    assert run["status"] == "success", run
    assert run["progress"] == 100
    run_id = run["id"]

    detail = client.get(f"/api/runs/{run_id}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert len(detail_body["steps"]) == 7
    assert detail_body["scorecard"]["total"] == detail_body["score_total"]
    assert len(detail_body["scorecard"]["components"]) == 8

    steps = client.get(f"/api/runs/{run_id}/steps").json()
    assert len(steps["items"]) == 7
    assert len(steps["scorecards"]) == 7
    copy_step = next(item for item in steps["items"] if item["step_key"] == "marketing_copy")
    assert len(copy_step["output"]["copies"]) == 5
    assert copy_step["logs"]

    score = client.get(f"/api/runs/{run_id}/score").json()
    assert score["scorecard"]["total"] == run["score_total"]
    assert len(score["metrics"]) == 8
    assert score["scorecard"]["explanation"].startswith("总分 =")
    diversity = next(item for item in score["metrics"] if item["key"] == "diversity")
    assert "distinct_2gram_ratio" in diversity["inputs"]

    export_json = client.get(f"/api/runs/{run_id}/export", params={"format": "json"})
    assert export_json.status_code == 200
    assert "attachment" in export_json.headers["content-disposition"]
    report = export_json.json()
    assert report["run"]["id"] == run_id
    assert report["scorecard"]["total"] == report["run"]["score_total"]
    assert len(report["metrics"]) == 8
    assert report["run"]["steps"][3]["output"]

    export_csv = client.get(f"/api/runs/{run_id}/export", params={"format": "csv"})
    assert export_csv.status_code == 200
    csv_text = export_csv.text.lstrip("\ufeff")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    task_rows = [row for row in rows if row["scope"] == "task"]
    assert len(task_rows) == 8
    assert abs(sum(float(row["weighted"]) for row in task_rows) - float(report["scorecard"]["total"])) <= 0.2

    recompute = client.post(
        f"/api/runs/{run_id}/score/recompute",
        json={"weights": {"diversity": 1}},
    )
    assert recompute.status_code == 200, recompute.text
    recomputed = recompute.json()
    assert recomputed["scorecard"]["weights"]["diversity"] == 1.0
    assert recomputed["scorecard"]["total"] == diversity["score"]
    assert client.get(f"/api/runs/{run_id}").json()["score_total"] == diversity["score"]

    # second run with a different user -> comparison
    second_payload = _run_payload()
    second_payload["user_id"] = "u006"
    second_payload["product_id"] = "p013"
    second_payload["copies_count"] = 4
    second = client.post("/api/runs", params={"execute": "sync"}, json=second_payload)
    assert second.status_code == 202
    second_id = second.json()["id"]
    comparison = client.get("/api/runs/compare", params={"base_id": run_id, "target_id": second_id})
    assert comparison.status_code == 200
    comparison_body = comparison.json()
    assert len(comparison_body["component_diff"]) == 8
    assert len(comparison_body["step_latency_diff"]) >= 7
    assert comparison_body["base"]["id"] == run_id
    assert comparison_body["target"]["id"] == second_id

    events = client.get(f"/api/runs/{run_id}/events")
    assert events.status_code == 200
    assert "run_finished" in events.text
    assert "stream_end" in events.text

    rerun = client.post(f"/api/runs/{run_id}/rerun")
    assert rerun.status_code == 202
    rerun_id = rerun.json()["id"]
    for _ in range(50):
        status = client.get(f"/api/runs/{rerun_id}").json()
        if status["status"] in {"success", "failed", "degraded"}:
            break
        time.sleep(0.1)
    assert status["status"] in {"success", "degraded"}
    assert status["pipeline_snapshot"][0]["agent_key"] == "user_portrait"


def test_settings_and_recompute_validation(client):
    settings = client.get("/api/settings").json()
    assert settings["model_mode"] == "mock"
    assert abs(sum(settings["weights"].values()) - 1.0) < 1e-6

    updated = client.put(
        "/api/settings",
        json={
            "weights": {"compliance": 3, "marketing_quality": 1},
            "compliance_words": ["夸大", "夸大", "  "],
            "mock_latency_ms": 0,
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["weights"]["compliance"] == 0.75
    assert body["compliance_words"] == ["夸大"]

    bad = client.put("/api/settings", json={"weights": {"compliance": -1}})
    assert bad.status_code == 400

    deepseek = client.put("/api/settings", json={"model_mode": "deepseek"})
    assert deepseek.status_code == 200
    assert deepseek.json()["deepseek_configured"] is False
    client.put("/api/settings", json={"model_mode": "mock"})


def test_api_key_can_be_saved_encrypted_and_cleared(client, db):
    from app.models import AppSetting

    secret = "sk-test-1234567890"
    saved = client.put(
        "/api/settings",
        json={"model_mode": "deepseek", "deepseek_api_key": secret, "deepseek_base_url": "https://api.deepseek.com"},
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["deepseek_configured"] is True
    assert body["deepseek_api_key_set"] is True
    assert body["deepseek_api_key_hint"].endswith("7890")
    assert body["deepseek_key_source"] == "settings"
    assert secret not in saved.text

    read = client.get("/api/settings")
    assert secret not in read.text
    assert read.json()["deepseek_api_key_set"] is True
    health = client.get("/api/health").json()
    assert health["deepseek_configured"] is True

    settings_row = db.get(AppSetting, "app_settings")
    secret_row = db.get(AppSetting, "deepseek_api_secret")
    assert secret not in str(settings_row.value)
    token = secret_row.value["token"]
    assert token.startswith("dpapi:") or token.startswith("b64:")
    assert secret not in token

    cleared = client.put("/api/settings", json={"deepseek_api_key": ""})
    assert cleared.status_code == 200
    assert cleared.json()["deepseek_configured"] is False
    assert cleared.json()["deepseek_api_key_set"] is False

    no_key = client.post("/api/settings/test-deepseek", json={})
    assert no_key.status_code == 400
    assert "API Key" in no_key.json()["detail"]


def test_custom_agent_can_join_pipeline(client):
    created = client.post(
        "/api/agents",
        json={
            "name": "渠道文案体检",
            "description": "自定义智能体：检查渠道适配",
            "output_schema": {
                "type": "object",
                "required": ["summary", "channel_score", "tips"],
                "properties": {
                    "summary": {"type": "string"},
                    "channel_score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "tips": {"type": "array", "items": {"type": "string"}},
                },
            },
            "prompt_template": "检查 {{ channel }} 渠道：{{ json:product }} / {{ json:user }}",
            "timeout_seconds": 5,
            "max_retries": 0,
        },
    )
    assert created.status_code == 201, created.text
    agent = created.json()

    tested = client.post(f"/api/agents/{agent['id']}/test", json={"input": {}})
    assert tested.status_code == 200
    assert tested.json()["ok"] is True
    assert tested.json()["schema_valid"] is True

    payload = _run_payload("free_form")
    payload["pipeline"] = [
        {"agent_key": "user_portrait", "critical": True},
        {"agent_key": agent["key"], "critical": False},
        {"agent_key": "quality_review", "critical": True},
    ]
    run = client.post("/api/runs", params={"execute": "sync"}, json=payload)
    assert run.status_code == 202, run.text
    run_id = run.json()["id"]
    steps = client.get(f"/api/runs/{run_id}/steps").json()["items"]
    custom_step = next(item for item in steps if item["agent_key"] == agent["key"])
    assert custom_step["status"] == "success"
    assert custom_step["output"]["summary"]
    assert client.get(f"/api/runs/{run_id}").json()["status"] == "success"

    disabled = client.patch(f"/api/agents/{agent['id']}", json={"enabled": False})
    assert disabled.status_code == 200
    blocked = client.post("/api/runs", params={"execute": "sync"}, json=payload)
    assert blocked.status_code == 400
    assert "已停用" in blocked.json()["detail"]


def test_import_validation_and_errors(client):
    dry = client.post(
        "/api/users/import",
        json={
            "items": [
                {"name": "测试导入用户", "city": "上海", "city_tier": "一线", "phone": "13800138000"},
                {"age": 30},
            ],
            "dry_run": True,
        },
    )
    assert dry.status_code == 200
    assert dry.json()["imported"] == 1
    assert dry.json()["skipped"] == 1
    assert client.get("/api/users").json()["total"] == 30

    imported = client.post(
        "/api/users/import",
        json={"items": [{"name": "测试导入用户", "city": "上海", "city_tier": "一线"}]},
    )
    assert imported.status_code == 200
    assert imported.json()["imported"] == 1
    users = client.get("/api/users").json()
    assert users["total"] == 31
    new_user = users["items"][-1]
    assert new_user["name_masked"] == "测**"

    products = client.post(
        "/api/products/import",
        json={"items": [{"title": "测试商品", "category": "测试", "price": 99, "selling_points": ["测试卖点"]}]},
    )
    assert products.status_code == 200
    assert products.json()["imported"] == 1

    bad_goal = client.post("/api/runs", params={"execute": "sync"}, json={**_run_payload(), "goal_key": "missing"})
    assert bad_goal.status_code == 400
    missing_user = client.post("/api/runs", params={"execute": "sync"}, json={**_run_payload(), "user_id": "u_missing"})
    assert missing_user.status_code == 400
