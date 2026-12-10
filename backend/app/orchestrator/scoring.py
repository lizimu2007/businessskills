"""Quantitative, explainable and recomputable scoring engine (formula v1.0).

Every component exposes: normalised weight, raw score, weighted score, formula,
input values, evidence and itemised deductions. Nothing is random.
"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from ..agents.validation import validate_instance
from ..compliance import scan_artifacts
from ..models import AgentDefinition, GoalTemplate, MetricRecord, ScoreCard, StepRun, TaskRun, now_ms
from ..schemas import DEFAULT_WEIGHTS, WEIGHT_KEYS, normalize_weights
from ..settings_store import get_settings
from ..text_utils import (
    avg_pairwise_jaccard,
    clip,
    distinct_ngram_ratio,
    repeated_bigrams,
)

LABELS = {
    "goal_completion": "目标达成",
    "marketing_quality": "营销质量",
    "personalization": "个性化",
    "diversity": "多样性",
    "compliance": "合规",
    "efficiency": "效率",
    "stability": "稳定性",
    "cost_control": "成本控制",
}

FORMULAS = {
    "goal_completion": "100 × (0.60 × 交付物齐全率 + 0.40 × Schema 通过率)",
    "marketing_quality": "100 × (0.45 × 卖点覆盖率 + 0.30 × CTA 完整率 + 0.25 × 渠道长度适配率)",
    "personalization": "100 × (0.35 × 类目命中 + 0.35 × 标签命中率 + 0.15 × 价格带命中 + 0.15 × 生命周期命中)",
    "diversity": "100 × (0.55 × distinct-2gram 比例 + 0.45 × (1 − 平均两两 Jaccard))",
    "compliance": "max(0, 100 − Σ 违规扣分)（绝对化 8 / 敏感词 15 / 夸大承诺 12 / 价格不一致 20）",
    "efficiency": "max(0, 100 − 50 × min(1.5, 总时延 ÷ 时延预算) ÷ 1.5)",
    "stability": "clamp(0, 100, 100 × 有效成功率 − 8 × 降级步骤 − 18 × 失败步骤 − 5 × 重试次数)",
    "cost_control": "max(0, 100 − 40 × min(1, 成本 ÷ 算力预算) − 60 × max(0, 成本 ÷ 算力预算 − 1))",
}

CHANNEL_LIMITS = {
    "小红书": {"title_max": 20, "body_min": 180, "body_max": 520},
    "抖音": {"title_max": 26, "body_min": 120, "body_max": 320},
    "微信": {"title_max": 28, "body_min": 240, "body_max": 700},
    "电商详情页": {"title_max": 36, "body_min": 300, "body_max": 900},
    "直播间": {"title_max": 22, "body_min": 160, "body_max": 440},
    "短信": {"title_max": 16, "body_min": 40, "body_max": 70},
}

PRICE_HINTS = {
    "低": ["百元", "平价", "性价比", "学生党", "划算"],
    "中": ["品质", "中端", "日常", "咖啡钱", "预算"],
    "中高": ["轻奢", "进阶", "质感", "品质"],
    "高": ["高端", "长期主义", "质感", "尊享"],
}
LIFECYCLE_HINTS = {
    "潜客": ["第一次", "观望", "功课", "了解", "对比"],
    "新客": ["首单", "新手", "开始", "第一次体验", "入门"],
    "活跃": ["复购", "常用", "持续", "回购", "日常"],
    "沉睡": ["好久不见", "回来", "唤醒", "距离上次", "回归"],
    "流失": ["重新", "挽回", "修复", "专属", "再次"],
    "高价值": ["会员", "专属", "尊享", "长期", "VIP"],
}
CTA_HINTS = ["点击", "私信", "收藏", "下单", "回复", "扣", "领取", "查看", "加购", "拍", "链接", "评论", "点进", "主页", "购物车", "锁定", "短链"]

GRADES = [(92, "S"), (85, "A"), (75, "B"), (65, "C"), (0, "D")]


def _grade(total: float) -> str:
    for threshold, grade in GRADES:
        if total >= threshold:
            return grade
    return "D"


def _iter_strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key.startswith("_"):
                continue
            yield from _iter_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_strings(item)


def _text_blob(value: Any) -> str:
    return "\n".join(_iter_strings(value))


def _find_key(value: Any, key: str, depth: int = 0) -> Any:
    if depth > 8:
        return None
    if isinstance(value, dict):
        if key in value:
            return value[key]
        for item in value.values():
            found = _find_key(item, key, depth + 1)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_key(item, key, depth + 1)
            if found is not None:
                return found
    return None


def _extract_copies(artifacts: dict[str, Any]) -> list[dict[str, Any]]:
    copies: list[dict[str, Any]] = []
    for value in artifacts.values():
        found = _find_key(value, "copies")
        if isinstance(found, list):
            copies.extend(item for item in found if isinstance(item, dict))
    return copies


def _extract_selling_points(artifacts: dict[str, Any], product: dict[str, Any]) -> list[str]:
    for value in artifacts.values():
        found = _find_key(value, "core_selling_points")
        if isinstance(found, list) and found:
            points = [item.get("point") for item in found if isinstance(item, dict) and item.get("point")]
            if points:
                return points
    return [sp for sp in (product.get("selling_points") or []) if sp]


def _deduction(reason: str, points: float, evidence: str = "") -> dict[str, Any]:
    return {"reason": reason, "points": round(float(points), 1), "evidence": evidence}


def _component(
    key: str,
    score: float,
    weight: float,
    inputs: dict[str, Any],
    deductions: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
    formula: str | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "label": LABELS[key],
        "score": round(max(0.0, min(100.0, score)), 1),
        "weight": round(weight, 6),
        "weighted": round(max(0.0, min(100.0, score)) * weight, 2),
        "formula": formula or FORMULAS[key],
        "inputs": inputs,
        "deductions": deductions,
        "evidence": evidence,
    }


# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------
def score_goal_completion(
    run: TaskRun,
    goal: GoalTemplate | None,
    steps: list[StepRun],
    artifacts: dict[str, Any],
    agents: dict[str, AgentDefinition],
) -> dict[str, Any]:
    deliverables = list((goal.deliverables if goal else []) or [])
    if not deliverables:
        deliverables = [step.agent_key for step in steps if step.critical]
    agent_map: dict[str, StepRun] = {}
    for step in steps:
        agent_map[step.agent_key] = step
    present = degraded = missing = 0
    details = []
    deductions = []
    for deliverable in deliverables:
        step = agent_map.get(deliverable)
        output = artifacts.get(step.step_key) if step else None
        if not output:
            missing += 1
            details.append({"deliverable": deliverable, "status": "missing"})
            deductions.append(_deduction(f"缺少交付物「{deliverable}」", 60 / max(1, len(deliverables)), "未找到该步骤产物"))
            continue
        if isinstance(output, dict) and output.get("_degraded"):
            degraded += 1
            details.append({"deliverable": deliverable, "status": "degraded"})
            deductions.append(_deduction(f"交付物「{deliverable}」为降级占位", 30 / max(1, len(deliverables)), output.get("_degraded_reason", "")))
        else:
            present += 1
            details.append({"deliverable": deliverable, "status": "present"})

    schema_pass = schema_total = 0
    schema_details = []
    for step in steps:
        if step.status not in {"success", "degraded"}:
            continue
        agent = agents.get(step.agent_id or "")
        if not agent:
            continue
        schema_total += 1
        errors = validate_instance(step.output, agent.output_schema or {})
        if errors:
            schema_details.append({"step_key": step.step_key, "valid": False, "errors": errors[:3]})
            deductions.append(_deduction(f"步骤「{step.label}」输出未通过 Schema", 40 / max(1, len(steps)), "；".join(errors[:2])))
        else:
            schema_pass += 1
            schema_details.append({"step_key": step.step_key, "valid": True, "errors": []})

    presence_ratio = (present + 0.5 * degraded) / max(1, len(deliverables))
    schema_ratio = schema_pass / schema_total if schema_total else 0.0
    score = 100 * (0.6 * presence_ratio + 0.4 * schema_ratio)
    return _component(
        "goal_completion",
        score,
        run.weights.get("goal_completion", 0),
        {
            "deliverables_required": len(deliverables),
            "present": present,
            "degraded": degraded,
            "missing": missing,
            "presence_ratio": round(presence_ratio, 4),
            "schema_pass": schema_pass,
            "schema_total": schema_total,
            "schema_ratio": round(schema_ratio, 4),
        },
        deductions,
        [{"type": "deliverable", "items": details}, {"type": "schema", "items": schema_details}],
    )


def score_marketing_quality(
    run: TaskRun,
    artifacts: dict[str, Any],
    product: dict[str, Any],
    channel: str,
) -> dict[str, Any]:
    copies = _extract_copies(artifacts)
    if not copies:
        return _component(
            "marketing_quality",
            0,
            run.weights.get("marketing_quality", 0),
            {"copy_count": 0},
            [_deduction("未找到任何营销文案产物", 100, "copies 字段缺失")],
            [],
        )
    sps = _extract_selling_points(artifacts, product)[:5]
    texts = []
    for copy in copies:
        texts.append(" ".join(str(copy.get(field) or "") for field in ("title", "body", "cta")))
    covered = [sp for sp in sps if any(sp in text for text in texts)]
    coverage = len(covered) / max(1, len(sps))
    cta_ok = 0
    for copy in copies:
        cta = str(copy.get("cta") or "")
        if cta and any(hint in cta or hint in str(copy.get("body") or "") for hint in CTA_HINTS):
            cta_ok += 1
    cta_ratio = cta_ok / len(copies)

    length_ok = 0
    length_details = []
    limits = CHANNEL_LIMITS.get(channel, CHANNEL_LIMITS["小红书"])
    for copy in copies:
        title = str(copy.get("title") or "")
        body = str(copy.get("body") or "")
        copy_channel = str(copy.get("channel") or channel)
        limit = CHANNEL_LIMITS.get(copy_channel, limits)
        ok = len(title) <= limit["title_max"] and limit["body_min"] <= len(body) <= limit["body_max"]
        if ok:
            length_ok += 1
        length_details.append(
            {
                "copy_id": copy.get("id"),
                "channel": copy_channel,
                "title_len": len(title),
                "title_max": limit["title_max"],
                "body_len": len(body),
                "body_range": [limit["body_min"], limit["body_max"]],
                "ok": ok,
            }
        )
    length_ratio = length_ok / len(copies)
    score = 100 * (0.45 * coverage + 0.30 * cta_ratio + 0.25 * length_ratio)
    deductions = []
    if coverage < 1:
        for sp in sps:
            if sp not in covered:
                deductions.append(_deduction(f"卖点「{sp}」未在文案中出现", 45 / max(1, len(sps)), sp))
    if cta_ratio < 1:
        deductions.append(_deduction(f"{len(copies) - cta_ok} 条文案缺少明确 CTA", 30 * (1 - cta_ratio), "CTA 需包含动作动词"))
    if length_ratio < 1:
        deductions.append(_deduction(f"{len(copies) - length_ok} 条文案长度不符合渠道规范", 25 * (1 - length_ratio), json.dumps(length_details[:2], ensure_ascii=False)))
    return _component(
        "marketing_quality",
        score,
        run.weights.get("marketing_quality", 0),
        {
            "copy_count": len(copies),
            "selling_point_coverage": round(coverage, 4),
            "covered_points": covered,
            "missing_points": [sp for sp in sps if sp not in covered],
            "cta_ratio": round(cta_ratio, 4),
            "length_fit_ratio": round(length_ratio, 4),
            "channel": channel,
        },
        deductions,
        [
            {"type": "copies", "items": [{"id": c.get("id"), "title": c.get("title"), "cta": c.get("cta")} for c in copies[:5]]},
            {"type": "length", "items": length_details},
        ],
    )


def score_personalization(run: TaskRun, artifacts: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    if not user:
        return _component(
            "personalization",
            0,
            run.weights.get("personalization", 0),
            {"user": None},
            [_deduction("缺少用户画像快照", 100, "input_snapshot.user 为空")],
            [],
        )
    blob = _text_blob(artifacts)
    cats = [cat for cat in (user.get("preferred_categories") or []) if cat]
    tags = [tag for tag in (user.get("tags") or []) if tag]
    category_hits = [cat for cat in cats if cat in blob]
    tag_hits = [tag for tag in tags if tag in blob]
    price_band = user.get("price_band") or "中"
    price_hits = [hint for hint in PRICE_HINTS.get(price_band, []) if hint in blob]
    lifecycle = user.get("lifecycle_stage") or "活跃"
    lifecycle_hits = [hint for hint in LIFECYCLE_HINTS.get(lifecycle, []) if hint in blob]

    category_ratio = 1.0 if not cats else len(category_hits) / len(cats)
    tag_ratio = len(tag_hits) / max(1, len(tags))
    price_ratio = min(1.0, len(price_hits) / 2)
    lifecycle_ratio = min(1.0, len(lifecycle_hits) / 1)
    score = 100 * (0.35 * category_ratio + 0.35 * tag_ratio + 0.15 * price_ratio + 0.15 * lifecycle_ratio)
    deductions = []
    if cats and not category_hits:
        deductions.append(_deduction("未命中偏好类目", 35, "、".join(cats)))
    elif cats and category_ratio < 1:
        deductions.append(_deduction("仅命中部分偏好类目", 35 * (1 - category_ratio), "、".join(cats)))
    if tags and tag_ratio < 1:
        deductions.append(_deduction(f"画像标签命中 {len(tag_hits)}/{len(tags)}", 35 * (1 - tag_ratio), "、".join(tags)))
    if not price_hits:
        deductions.append(_deduction(f"价格带「{price_band}」没有对应表达", 15, "建议使用：" + "、".join(PRICE_HINTS.get(price_band, []))))
    if not lifecycle_hits:
        deductions.append(_deduction(f"生命周期「{lifecycle}」没有对应表达", 15, "建议使用：" + "、".join(LIFECYCLE_HINTS.get(lifecycle, []))))
    return _component(
        "personalization",
        score,
        run.weights.get("personalization", 0),
        {
            "preferred_categories": cats,
            "category_hits": category_hits,
            "tags": tags,
            "tag_hits": tag_hits,
            "price_band": price_band,
            "price_hits": price_hits,
            "lifecycle_stage": lifecycle,
            "lifecycle_hits": lifecycle_hits,
            "ratios": {
                "category": round(category_ratio, 4),
                "tags": round(tag_ratio, 4),
                "price": round(price_ratio, 4),
                "lifecycle": round(lifecycle_ratio, 4),
            },
        },
        deductions,
        [
            {"check": "偏好类目", "expected": cats, "hit": category_hits},
            {"check": "画像标签", "expected": tags, "hit": tag_hits},
            {"check": "价格带", "expected": PRICE_HINTS.get(price_band, []), "hit": price_hits},
            {"check": "生命周期", "expected": LIFECYCLE_HINTS.get(lifecycle, []), "hit": lifecycle_hits},
        ],
    )


def score_diversity(run: TaskRun, artifacts: dict[str, Any]) -> dict[str, Any]:
    copies = _extract_copies(artifacts)
    texts = [
        " ".join(str(copy.get(field) or "") for field in ("title", "body"))
        for copy in copies
        if copy.get("body") or copy.get("title")
    ]
    if len(texts) < 2:
        return _component(
            "diversity",
            20 if texts else 0,
            run.weights.get("diversity", 0),
            {"copy_count": len(texts)},
            [_deduction("文案数量不足 2 条，无法计算多样性", 80 if texts else 100, f"当前 {len(texts)} 条")],
            [],
        )
    distinct = distinct_ngram_ratio(texts)
    jaccard = avg_pairwise_jaccard(texts)
    score = 100 * (0.55 * distinct + 0.45 * (1 - jaccard))
    deductions = []
    if jaccard > 0.35:
        deductions.append(_deduction(f"两两 Jaccard 相似度偏高（{jaccard:.2f}）", min(45, (jaccard - 0.35) * 100), "建议调整叙事角度与句式"))
    if distinct < 0.75:
        deductions.append(_deduction(f"distinct-2gram 比例偏低（{distinct:.2f}）", min(40, (0.75 - distinct) * 100), "重复二元词组过多"))
    return _component(
        "diversity",
        score,
        run.weights.get("diversity", 0),
        {
            "copy_count": len(texts),
            "distinct_2gram_ratio": round(distinct, 4),
            "avg_pairwise_jaccard": jaccard,
            "most_repeated_bigrams": repeated_bigrams(texts, 6),
        },
        deductions,
        [{"type": "repetition", "items": repeated_bigrams(texts, 6)}],
    )


def score_compliance(
    run: TaskRun,
    artifacts: dict[str, Any],
    product: dict[str, Any],
    settings: dict[str, Any],
    step_labels: dict[str, str],
) -> dict[str, Any]:
    # Never scan the compliance/quality report itself: it legitimately quotes
    # banned words as evidence, which would otherwise be double-counted.
    scannable = {
        key: value
        for key, value in artifacts.items()
        if "compliance" not in key
        and "quality" not in key
        and not (isinstance(value, dict) and ("violations" in value or "verdict" in value))
    }
    report = scan_artifacts(
        scannable,
        absolute_words=settings.get("absolute_words") or [],
        sensitive_words=settings.get("compliance_words") or [],
        product=product,
        step_labels=step_labels,
    )
    deductions = []
    for violation in report["violations"][:30]:
        deductions.append(
            _deduction(
                f"{violation['type_label']}「{violation['term']}」",
                violation["deduction"],
                f"{violation['step_label']} / {violation['field']}：{violation['snippet']}",
            )
        )
    agent_checks = []
    for step_key, artifact in artifacts.items():
        if isinstance(artifact, dict) and "risk_level" in artifact and "violations" in artifact:
            agent_checks.append(
                {
                    "step_key": step_key,
                    "passed": artifact.get("passed"),
                    "risk_level": artifact.get("risk_level"),
                    "violation_count": len(artifact.get("violations") or []),
                    "agrees_with_rules": (artifact.get("passed") == report["passed"]),
                }
            )
    return _component(
        "compliance",
        report["score"],
        run.weights.get("compliance", 0),
        {
            "violation_count": len(report["violations"]),
            "total_deduction": report["total_deduction"],
            "risk_level": report["risk_level"],
            "price_checks": report["price_consistency"]["checked"],
            "price_passed": report["price_consistency"]["passed"],
            "price_issues": report["price_consistency"]["issues"][:5],
            "agent_cross_check": agent_checks,
            "absolute_word_count": len(settings.get("absolute_words") or []),
            "sensitive_word_count": len(settings.get("compliance_words") or []),
        },
        deductions,
        [{"type": "violation", "items": report["violations"][:20]}],
    )


def score_efficiency(run: TaskRun, steps: list[StepRun], settings: dict[str, Any]) -> dict[str, Any]:
    budget = int(settings.get("latency_budget_ms") or 90000)
    total = int(run.total_latency_ms or sum(step.latency_ms or 0 for step in steps))
    ratio = total / max(1, budget)
    score = max(0.0, 100 - 50 * min(1.5, ratio) / 1.5)
    deductions = []
    if ratio > 0.6:
        deductions.append(
            _deduction(f"总时延 {total}ms 占预算 {budget}ms 的 {ratio:.0%}", min(60, 50 * min(1.5, ratio) / 1.5), "可降低 Mock 延迟或减少非关键步骤")
        )
    slowest = sorted(steps, key=lambda step: step.latency_ms or 0, reverse=True)[:3]
    return _component(
        "efficiency",
        score,
        run.weights.get("efficiency", 0),
        {
            "total_latency_ms": total,
            "latency_budget_ms": budget,
            "ratio": round(ratio, 4),
            "avg_step_latency_ms": round(total / max(1, len(steps)), 1),
            "slowest_steps": [{"label": s.label, "latency_ms": s.latency_ms} for s in slowest],
        },
        deductions,
        [{"type": "step_latency", "items": [{"step": s.step_key, "latency_ms": s.latency_ms, "progress": s.progress} for s in steps]}],
    )


def score_stability(run: TaskRun, steps: list[StepRun]) -> dict[str, Any]:
    total = max(1, len(steps))
    success = sum(1 for step in steps if step.status == "success")
    degraded = sum(1 for step in steps if step.status == "degraded")
    failed = sum(1 for step in steps if step.status == "failed")
    pending = sum(1 for step in steps if step.status == "pending")
    retries = sum(max(0, (step.attempts or 0) - 1) for step in steps)
    effective = success + 0.5 * degraded
    success_rate = effective / total
    score = 100 * success_rate - 8 * degraded - 18 * failed - 5 * retries
    score = max(0.0, min(100.0, score))
    deductions = []
    for step in steps:
        if step.status == "degraded":
            deductions.append(_deduction(f"步骤「{step.label}」降级", 8, step.error or step.fallback_reason))
        elif step.status == "failed":
            deductions.append(_deduction(f"步骤「{step.label}」失败", 18, step.error))
        elif step.status == "pending":
            deductions.append(_deduction(f"步骤「{step.label}」未执行（任务中断）", 18, run.error_message))
        if (step.attempts or 0) > 1:
            deductions.append(_deduction(f"步骤「{step.label}」重试 {step.attempts - 1} 次", 5 * (step.attempts - 1), step.error))
    return _component(
        "stability",
        score,
        run.weights.get("stability", 0),
        {
            "step_count": total,
            "success": success,
            "degraded": degraded,
            "failed": failed,
            "pending": pending,
            "retries": retries,
            "success_rate": round(success_rate, 4),
            "run_status": run.status,
        },
        deductions,
        [{"type": "steps", "items": [{"step": s.step_key, "status": s.status, "attempts": s.attempts, "degraded": s.degraded, "error": s.error} for s in steps]}],
    )


def score_cost(run: TaskRun, steps: list[StepRun], input_snapshot: dict[str, Any]) -> dict[str, Any]:
    params = input_snapshot.get("params") or {}
    budget = float(params.get("compute_budget") or 0.05)
    cost = float(run.total_cost or sum(step.cost or 0 for step in steps))
    ratio = cost / max(0.000001, budget)
    score = max(0.0, 100 - 40 * min(1, ratio) - 60 * max(0, min(1, ratio - 1)))
    deductions = []
    if ratio > 0.25:
        deductions.append(
            _deduction(
                f"模型成本 ¥{cost:.4f} 已使用算力预算的 {ratio:.0%}",
                min(40, 40 * min(1, ratio)),
                "建议减少生成条数或缩短提示词",
            )
        )
    return _component(
        "cost_control",
        score,
        run.weights.get("cost_control", 0),
        {
            "estimated_cost": round(cost, 6),
            "compute_budget": budget,
            "ratio": round(ratio, 4),
            "total_tokens": run.total_tokens,
            "cost_per_step": round(cost / max(1, len(steps)), 6),
        },
        deductions,
        [{"type": "step_cost", "items": [{"step": s.step_key, "tokens": s.tokens, "cost": s.cost} for s in steps]}],
    )


# ---------------------------------------------------------------------------
# Step-level scoring
# ---------------------------------------------------------------------------
def _score_step(step: StepRun, agent: AgentDefinition | None, settings: dict[str, Any]) -> dict[str, Any]:
    output = step.output or {}
    required = list((agent.output_schema or {}).get("required") or []) if agent else []
    fields_present = sum(1 for field in required if isinstance(output, dict) and field in output)
    field_ratio = fields_present / max(1, len(required)) if required else (1.0 if output else 0.0)
    schema_errors = validate_instance(output, (agent.output_schema if agent else {}) or {}) if output else ["无产物"]
    schema_score = 100.0 if not schema_errors else 0.0
    status_score = {"success": 100.0, "degraded": 55.0, "failed": 0.0, "pending": 0.0, "running": 0.0}.get(step.status, 0.0)
    status_score = max(0.0, status_score - 5 * max(0, (step.attempts or 0) - 1))
    latency_budget = max(1000, int(settings.get("latency_budget_ms") or 90000) / 5)
    latency_ratio = (step.latency_ms or 0) / latency_budget
    latency_score = max(0.0, 100 - 50 * min(1.5, latency_ratio) / 1.5)
    fidelity = 55.0 if step.degraded else (100.0 if step.status == "success" else 0.0)
    components = [
        {
            "key": "output_completeness",
            "label": "产物完整",
            "weight": 0.40,
            "score": round(100 * (0.6 * field_ratio + 0.4 * (schema_score / 100)) if output else 0.0, 1),
            "formula": "100 × (0.60 × 必填字段齐全率 + 0.40 × Schema 通过)",
            "inputs": {"required": required, "fields_present": fields_present, "schema_errors": schema_errors[:4]},
        },
        {
            "key": "reliability",
            "label": "运行稳定",
            "weight": 0.25,
            "score": round(status_score, 1),
            "formula": "状态分 − 5 × 重试次数（success=100 / degraded=55 / failed=0）",
            "inputs": {"status": step.status, "attempts": step.attempts, "degraded": step.degraded},
        },
        {
            "key": "latency",
            "label": "步骤时延",
            "weight": 0.20,
            "score": round(latency_score, 1),
            "formula": "max(0, 100 − 50 × min(1.5, 时延 ÷ 步骤预算) ÷ 1.5)",
            "inputs": {"latency_ms": step.latency_ms, "latency_budget_ms": round(latency_budget)},
        },
        {
            "key": "model_fidelity",
            "label": "模型可信",
            "weight": 0.15,
            "score": round(fidelity, 1),
            "formula": "success=100；降级/回退=55；失败=0",
            "inputs": {"model_used": step.model_used, "fallback_reason": step.fallback_reason},
        },
    ]
    total = sum(component["score"] * component["weight"] for component in components)
    return {
        "total": round(total, 1),
        "components": components,
        "weights": {c["key"]: c["weight"] for c in components},
        "formula_version": "step-v1.0",
        "explanation": "步骤分 = " + " + ".join(f"{c['weight']:.2f}×{c['score']:.1f}" for c in components) + f" = {total:.1f}",
    }


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def compute_run_score(
    db: Session,
    run: TaskRun,
    *,
    weights: dict[str, float] | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    settings = get_settings(db)
    steps = sorted(run.steps, key=lambda step: step.step_index)
    agents = {agent.id: agent for agent in db.query(AgentDefinition).all()}
    inputs = run.input_snapshot or {}
    user = inputs.get("user") or {}
    product = inputs.get("product") or {}
    artifacts: dict[str, Any] = {}
    step_labels: dict[str, str] = {}
    for step in steps:
        if step.output:
            artifacts[step.step_key] = step.output
        step_labels[step.step_key] = step.label

    raw_weights = weights or run.weights or DEFAULT_WEIGHTS
    normalized = normalize_weights(raw_weights)
    if not normalized:
        normalized = normalize_weights(DEFAULT_WEIGHTS)
    # Use the freshly normalised weights for the component maths.
    run.weights = normalized

    components = [
        score_goal_completion(run, db.query(GoalTemplate).filter(GoalTemplate.key == run.goal_key).first(), steps, artifacts, agents),
        score_marketing_quality(run, artifacts, product, run.channel),
        score_personalization(run, artifacts, user),
        score_diversity(run, artifacts),
        score_compliance(run, artifacts, product, settings, step_labels),
        score_efficiency(run, steps, settings),
        score_stability(run, steps),
        score_cost(run, steps, inputs),
    ]
    order = {key: index for index, key in enumerate(WEIGHT_KEYS)}
    components.sort(key=lambda component: order.get(component["key"], 99))

    total = sum(component["score"] * component["weight"] for component in components)
    total = round(max(0.0, min(100.0, total)), 1)
    grade = _grade(total)
    explanation = (
        "总分 = "
        + " + ".join(
            f"{component['weight']:.3f}×{component['label']}({component['score']:.1f})"
            for component in components
        )
        + f" = {total:.1f}"
    )

    step_cards = []
    for step in steps:
        agent = agents.get(step.agent_id or "")
        step_cards.append(
            {
                "step_id": step.id,
                "step_key": step.step_key,
                "step_label": step.label,
                **_score_step(step, agent, settings),
            }
        )

    result = {
        "total": total,
        "grade": grade,
        "weights": normalized,
        "components": components,
        "formula_version": "v1.0",
        "explanation": explanation,
        "step_cards": step_cards,
        "computed_at": now_ms(),
    }

    if not persist:
        return result

    db.query(MetricRecord).filter(MetricRecord.run_id == run.id).delete()
    db.query(ScoreCard).filter(ScoreCard.run_id == run.id).delete()
    for component in components:
        db.add(
            MetricRecord(
                run_id=run.id,
                scope="task",
                key=component["key"],
                label=component["label"],
                score=component["score"],
                weight=component["weight"],
                formula=component["formula"],
                inputs=component["inputs"],
                deductions=component["deductions"],
                evidence=component["evidence"],
            )
        )
    for card in step_cards:
        db.add(
            ScoreCard(
                run_id=run.id,
                step_id=card["step_id"],
                scope="step",
                total=card["total"],
                grade=_grade(card["total"]),
                weights=card["weights"],
                components=card["components"],
                formula_version=card["formula_version"],
                explanation=card["explanation"],
            )
        )
        for component in card["components"]:
            db.add(
                MetricRecord(
                    run_id=run.id,
                    step_id=card["step_id"],
                    scope="step",
                    key=component["key"],
                    label=component["label"],
                    score=component["score"],
                    weight=component["weight"],
                    formula=component["formula"],
                    inputs=component["inputs"],
                    deductions=[],
                    evidence=[],
                )
            )
    db.add(
        ScoreCard(
            run_id=run.id,
            scope="task",
            total=total,
            grade=grade,
            weights=normalized,
            components=components,
            formula_version="v1.0",
            explanation=explanation,
        )
    )
    run.score_total = total
    db.commit()
    return result


def get_task_scorecard(db: Session, run: TaskRun) -> ScoreCard | None:
    return (
        db.query(ScoreCard)
        .filter(ScoreCard.run_id == run.id, ScoreCard.scope == "task")
        .order_by(ScoreCard.created_at.desc())
        .first()
    )
