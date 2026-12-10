"""Quantitative scoring: formulas, weights, deductions and recomputation."""
from __future__ import annotations

from app.models import GoalTemplate, TaskRun
from app.orchestrator.engine import create_run, execute_run_sync
from app.orchestrator.scoring import compute_run_score, score_compliance, score_diversity
from app.settings_store import get_settings
from app.text_utils import avg_pairwise_jaccard, distinct_ngram_ratio


def _finished_run(db) -> TaskRun:
    run = create_run(
        db,
        {
            "goal_key": "new_launch",
            "user_id": "u001",
            "product_id": "p001",
            "channel": "小红书",
            "tone": "真诚种草",
            "budget": 5000,
            "compute_budget": 0.05,
            "copies_count": 5,
        },
    )
    execute_run_sync(run.id, latency_override=0)
    db.expire_all()
    return db.get(TaskRun, run.id)


def test_all_eight_metrics_and_explanation(db):
    run = _finished_run(db)
    result = compute_run_score(db, run)
    components = result["components"]
    assert len(components) == 8
    assert {component["key"] for component in components} == {
        "goal_completion",
        "marketing_quality",
        "personalization",
        "diversity",
        "compliance",
        "efficiency",
        "stability",
        "cost_control",
    }
    assert abs(sum(component["weight"] for component in components) - 1.0) < 1e-6
    assert abs(result["total"] - sum(c["score"] * c["weight"] for c in components)) < 0.11
    assert "总分 =" in result["explanation"]
    assert result["formula_version"] == "v1.0"
    assert all(0 <= component["score"] <= 100 for component in components)
    assert all(component["formula"] for component in components)
    assert all(isinstance(component["inputs"], dict) for component in components)
    assert len(result["step_cards"]) == 7


def test_weight_change_recomputes_total(db):
    run = _finished_run(db)
    baseline = compute_run_score(db, run)
    diversity_only = compute_run_score(db, run, weights={"diversity": 1})
    diversity_component = next(c for c in diversity_only["components"] if c["key"] == "diversity")
    assert diversity_only["weights"]["diversity"] == 1.0
    assert diversity_only["total"] == diversity_component["score"]
    assert diversity_only["total"] != baseline["total"] or diversity_component["score"] == baseline["total"]

    goal_only = compute_run_score(db, run, weights={"goal_completion": 1})
    goal_component = next(c for c in goal_only["components"] if c["key"] == "goal_completion")
    assert goal_only["total"] == goal_component["score"]
    assert abs(sum(goal_only["weights"].values()) - 1.0) < 1e-6
    assert run.score_total == goal_only["total"]


def test_diversity_metric_is_real(db):
    run = _finished_run(db)
    artifact = {
        "marketing_copy": {
            "copies": [
                {"title": "完全不同的标题一", "body": "清晨跑步之后喝一杯温水，再整理今天的计划。"},
                {"title": "第二个标题", "body": "午后办公室里，把桌面收拾干净，效率自然回来。"},
                {"title": "第三种表达", "body": "周末露营的夜里，围坐聊天，火光照着每个人的脸。"},
            ]
        }
    }
    result = score_diversity(run, artifact)
    texts = [copy["title"] + copy["body"] for copy in artifact["marketing_copy"]["copies"]]
    assert result["inputs"]["copy_count"] == 3
    assert abs(result["inputs"]["avg_pairwise_jaccard"] - avg_pairwise_jaccard(texts)) < 1e-6
    assert abs(result["inputs"]["distinct_2gram_ratio"] - distinct_ngram_ratio(texts)) < 1e-3
    assert result["score"] > 70

    duplicate = {"marketing_copy": {"copies": [artifact["marketing_copy"]["copies"][0]] * 3}}
    duplicate_result = score_diversity(run, duplicate)
    assert duplicate_result["score"] < result["score"]
    assert duplicate_result["deductions"]


def test_compliance_finds_evidence_and_deducts(db):
    run = _finished_run(db)
    settings = get_settings(db)
    product = run.input_snapshot["product"]
    artifact = {
        "marketing_copy": {
            "copies": [
                {
                    "title": "全网第一的必备好物",
                    "body": "绝对有效，100%见效，只要 199 元，保证三天见效。",
                    "cta": "点击立即购买",
                }
            ]
        }
    }
    result = score_compliance(run, artifact, product, settings, {"marketing_copy": "营销文案"})
    assert result["score"] < 100
    assert result["deductions"]
    reasons = " ".join(item["reason"] for item in result["deductions"])
    assert "全网第一" in reasons or "绝对" in reasons or "100%" in reasons
    assert result["inputs"]["violation_count"] >= 3
    evidence = result["evidence"][0]["items"]
    assert evidence and evidence[0]["snippet"]
    assert result["inputs"]["price_checks"] >= 1


def test_goal_weights_are_normalized(db):
    goal = db.query(GoalTemplate).filter(GoalTemplate.key == "new_launch").one()
    assert abs(sum(goal.weight_template.values()) - 1.0) < 1e-6
