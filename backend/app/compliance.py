"""Deterministic compliance scanner shared by the compliance agent and the scorer."""
from __future__ import annotations

import re
from typing import Any, Iterable

from .text_utils import clip

SENSITIVE_TYPES = {
    "absolute": "绝对化用语",
    "sensitive": "敏感/违规词",
    "price": "价格表述不一致",
    "promise": "夸大承诺",
}

PROMISE_PATTERNS = [
    r"保证\s*(?:有效|见效|成功|瘦|白|治愈)",
    r"(?:三天|七天|一周|立刻|马上)\s*(?:见效|变白|瘦身|治愈)",
    r"百分百\s*(?:有效|成功)",
    r"无任何\s*(?:副作用|风险)",
]


def _iter_strings(value: Any, path: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key.startswith("_"):
                continue
            yield from _iter_strings(item, f"{path}.{key}".strip("."))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _iter_strings(item, f"{path}[{index}]")


def scan_artifacts(
    artifacts: dict[str, Any],
    *,
    absolute_words: list[str],
    sensitive_words: list[str],
    product: dict[str, Any] | None = None,
    step_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Rule-based compliance pass with evidence for every hit and a 0-100 score."""
    step_labels = step_labels or {}
    violations: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for step_key, artifact in artifacts.items():
        for path, text in _iter_strings(artifact, step_key):
            for word in absolute_words:
                if word and word in text:
                    key = (word, path)
                    if key in seen:
                        continue
                    seen.add(key)
                    violations.append(
                        {
                            "term": word,
                            "type": "absolute",
                            "type_label": SENSITIVE_TYPES["absolute"],
                            "step_key": step_key,
                            "step_label": step_labels.get(step_key, step_key),
                            "field": path,
                            "snippet": clip(text, 90),
                            "deduction": 8,
                            "suggestion": f"删除「{word}」这类绝对化表述，改用可验证的限定描述。",
                        }
                    )
            for word in sensitive_words:
                if word and word in text:
                    key = (word, path)
                    if key in seen:
                        continue
                    seen.add(key)
                    violations.append(
                        {
                            "term": word,
                            "type": "sensitive",
                            "type_label": SENSITIVE_TYPES["sensitive"],
                            "step_key": step_key,
                            "step_label": step_labels.get(step_key, step_key),
                            "field": path,
                            "snippet": clip(text, 90),
                            "deduction": 15,
                            "suggestion": f"「{word}」属于敏感表述，需删除或改为合规表达并补充依据。",
                        }
                    )
            for pattern in PROMISE_PATTERNS:
                match = re.search(pattern, text or "")
                if match:
                    key = (match.group(0), path)
                    if key in seen:
                        continue
                    seen.add(key)
                    violations.append(
                        {
                            "term": match.group(0),
                            "type": "promise",
                            "type_label": SENSITIVE_TYPES["promise"],
                            "step_key": step_key,
                            "step_label": step_labels.get(step_key, step_key),
                            "field": path,
                            "snippet": clip(text, 90),
                            "deduction": 12,
                            "suggestion": "删除疗效/时效承诺，改为描述产品属性与个体差异提示。",
                        }
                    )

    price_consistency = {"checked": 0, "issues": [], "passed": True}
    if product:
        original = float(product.get("original_price") or product.get("price") or 0)
        current = float(product.get("price") or 0)
        cost = product.get("cost")
        for step_key, artifact in artifacts.items():
            # Promo tiers, campaign budgets and review quotes are not price
            # claims about the product; only marketing copy is checked.
            if any(token in step_key for token in ("promo", "campaign", "review", "service")):
                continue
            for path, text in _iter_strings(artifact, step_key):
                for match in re.finditer(r"(\d+(?:\.\d+)?)\s*元", text):
                    price = float(match.group(1))
                    if price < 1:
                        continue
                    price_consistency["checked"] += 1
                    issue = None
                    if original and price > original * 1.05:
                        issue = f"文中价格 {price:g} 元高于商品原价 {original:g} 元"
                    elif cost is not None and price < float(cost) * 0.9:
                        issue = f"文中价格 {price:g} 元低于成本价 {float(cost):g} 元，存在亏损或虚假折扣风险"
                    if issue:
                        price_consistency["issues"].append(
                            {"step_key": step_key, "field": path, "detail": issue, "snippet": clip(text, 90)}
                        )
                        violations.append(
                            {
                                "term": f"{price:g}元",
                                "type": "price",
                                "type_label": SENSITIVE_TYPES["price"],
                                "step_key": step_key,
                                "step_label": step_labels.get(step_key, step_key),
                                "field": path,
                                "snippet": clip(text, 90),
                                "deduction": 20,
                                "suggestion": issue + "；请统一价格口径并保留优惠依据。",
                            }
                        )
        price_consistency["passed"] = not price_consistency["issues"]

    total_deduction = min(100, sum(v["deduction"] for v in violations))
    score = max(0, 100 - total_deduction)
    if score >= 90:
        risk_level = "低"
    elif score >= 70:
        risk_level = "中"
    else:
        risk_level = "高"
    return {
        "score": score,
        "risk_level": risk_level,
        "violations": violations,
        "total_deduction": total_deduction,
        "price_consistency": price_consistency,
        "passed": score >= 85 and price_consistency["passed"],
    }
