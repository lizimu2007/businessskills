"""Built-in agent catalogue: prompts, schemas and runtime metadata."""
from __future__ import annotations

from typing import Any

COMMON_INPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "user": {"type": "object", "description": "脱敏用户画像"},
        "product": {"type": "object", "description": "商品信息"},
        "goal": {"type": "object", "description": "工作目的"},
        "params": {"type": "object", "description": "渠道/语气/预算/条数"},
        "audience_stats": {"type": "object", "description": "种子人群聚合统计"},
        "catalog_candidates": {"type": "array", "description": "同类候选商品"},
        "prior_steps": {"type": "object", "description": "前序步骤产物，按 step_key 索引"},
    },
    "required": ["user", "product"],
}

PROFILE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "persona_name",
        "persona_summary",
        "lifecycle_insight",
        "consumption_power",
        "core_needs",
        "decision_style",
        "preferred_angle",
        "risk_flags",
        "evidence",
        "confidence",
    ],
    "properties": {
        "persona_name": {"type": "string"},
        "persona_summary": {"type": "string"},
        "lifecycle_insight": {"type": "string"},
        "consumption_power": {
            "type": "object",
            "required": ["level", "reason", "evidence"],
            "properties": {
                "level": {"type": "string"},
                "reason": {"type": "string"},
                "evidence": {"type": "array", "items": {"type": "string"}},
            },
        },
        "core_needs": {"type": "array", "items": {"type": "string"}, "minItems": 2},
        "decision_style": {"type": "string"},
        "preferred_angle": {"type": "string"},
        "risk_flags": {"type": "array", "items": {"type": "string"}},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["field", "value", "insight"],
                "properties": {
                    "field": {"type": "string"},
                    "value": {"type": "string"},
                    "insight": {"type": "string"},
                },
            },
        },
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}

SELLING_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["core_selling_points", "differentiators", "objection_handling", "summary"],
    "properties": {
        "core_selling_points": {
            "type": "array",
            "minItems": 2,
            "items": {
                "type": "object",
                "required": ["point", "evidence", "priority", "proof"],
                "properties": {
                    "point": {"type": "string"},
                    "evidence": {"type": "string"},
                    "priority": {"type": "integer"},
                    "proof": {"type": "string"},
                },
            },
        },
        "differentiators": {"type": "array", "items": {"type": "string"}},
        "objection_handling": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["objection", "response"],
                "properties": {
                    "objection": {"type": "string"},
                    "response": {"type": "string"},
                },
            },
        },
        "summary": {"type": "string"},
    },
}

AUDIENCE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["segments", "priority_segment", "insight", "stats_basis"],
    "properties": {
        "segments": {
            "type": "array",
            "minItems": 2,
            "items": {
                "type": "object",
                "required": ["name", "share", "description", "message_angle", "channels"],
                "properties": {
                    "name": {"type": "string"},
                    "share": {"type": "number"},
                    "description": {"type": "string"},
                    "message_angle": {"type": "string"},
                    "channels": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "priority_segment": {"type": "string"},
        "insight": {"type": "string"},
        "stats_basis": {"type": "object"},
    },
}

RECOMMEND_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["primary_recommendation", "alternatives", "bundle_suggestion", "next_best_action"],
    "properties": {
        "primary_recommendation": {
            "type": "object",
            "required": ["product_id", "title", "match_score", "reason", "evidence"],
            "properties": {
                "product_id": {"type": ["string", "null"]},
                "title": {"type": "string"},
                "match_score": {"type": "number"},
                "reason": {"type": "string"},
                "evidence": {"type": "array", "items": {"type": "string"}},
            },
        },
        "alternatives": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["product_id", "title", "match_score", "reason"],
                "properties": {
                    "product_id": {"type": ["string", "null"]},
                    "title": {"type": "string"},
                    "match_score": {"type": "number"},
                    "reason": {"type": "string"},
                },
            },
        },
        "bundle_suggestion": {
            "type": "object",
            "required": ["items", "rationale"],
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
                "rationale": {"type": "string"},
            },
        },
        "next_best_action": {"type": "string"},
    },
}

COPY_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["copies", "selling_points_used", "notes"],
    "properties": {
        "copies": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["id", "angle", "title", "body", "cta", "hashtags", "channel", "word_count"],
                "properties": {
                    "id": {"type": "string"},
                    "angle": {"type": "string"},
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                    "cta": {"type": "string"},
                    "hashtags": {"type": "array", "items": {"type": "string"}},
                    "channel": {"type": "string"},
                    "word_count": {"type": "integer"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "selling_points_used": {"type": "array", "items": {"type": "string"}},
        "channel_spec": {"type": "object"},
        "notes": {"type": "string"},
    },
}

PROMO_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["strategy_name", "discount_type", "tiers", "coupon_plan", "budget_allocation", "expected_uplift", "guardrails", "rationale"],
    "properties": {
        "strategy_name": {"type": "string"},
        "discount_type": {"type": "string"},
        "tiers": {"type": "array", "items": {"type": "object"}},
        "coupon_plan": {"type": "array", "items": {"type": "object"}},
        "budget_allocation": {"type": "array", "items": {"type": "object"}},
        "expected_uplift": {"type": "number"},
        "guardrails": {"type": "array", "items": {"type": "string"}},
        "rationale": {"type": "string"},
    },
}

CAMPAIGN_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["campaign_name", "big_idea", "phases", "channel_mix", "kpi_targets", "risks"],
    "properties": {
        "campaign_name": {"type": "string"},
        "big_idea": {"type": "string"},
        "phases": {"type": "array", "minItems": 2, "items": {"type": "object"}},
        "channel_mix": {"type": "array", "items": {"type": "object"}},
        "kpi_targets": {"type": "object"},
        "risks": {"type": "array", "items": {"type": "string"}},
    },
}

REVIEW_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["sentiment", "praise_topics", "complaint_topics", "insight_summary", "action_items"],
    "properties": {
        "sentiment": {
            "type": "object",
            "required": ["positive", "neutral", "negative"],
            "properties": {
                "positive": {"type": "integer"},
                "neutral": {"type": "integer"},
                "negative": {"type": "integer"},
            },
        },
        "praise_topics": {"type": "array", "items": {"type": "object"}},
        "complaint_topics": {"type": "array", "items": {"type": "object"}},
        "insight_summary": {"type": "string"},
        "action_items": {"type": "array", "items": {"type": "string"}},
    },
}

SERVICE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["scripts", "tone_guide", "forbidden_phrases"],
    "properties": {
        "scripts": {
            "type": "array",
            "minItems": 2,
            "items": {
                "type": "object",
                "required": ["scenario", "trigger", "content", "cta"],
                "properties": {
                    "scenario": {"type": "string"},
                    "trigger": {"type": "string"},
                    "content": {"type": "string"},
                    "cta": {"type": "string"},
                },
            },
        },
        "tone_guide": {"type": "array", "items": {"type": "string"}},
        "forbidden_phrases": {"type": "array", "items": {"type": "string"}},
    },
}

COMPLIANCE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["passed", "risk_level", "violations", "price_consistency", "summary", "fixes"],
    "properties": {
        "passed": {"type": "boolean"},
        "risk_level": {"type": "string", "enum": ["低", "中", "高"]},
        "violations": {"type": "array", "items": {"type": "object"}},
        "price_consistency": {"type": "object"},
        "summary": {"type": "string"},
        "fixes": {"type": "array", "items": {"type": "string"}},
    },
}

QUALITY_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["verdict", "overall", "dimensions", "issues", "highlights"],
    "properties": {
        "verdict": {"type": "string", "enum": ["pass", "revise"]},
        "overall": {"type": "number", "minimum": 0, "maximum": 100},
        "dimensions": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "score", "comment"],
                "properties": {
                    "name": {"type": "string"},
                    "score": {"type": "number"},
                    "comment": {"type": "string"},
                },
            },
        },
        "issues": {"type": "array", "items": {"type": "object"}},
        "highlights": {"type": "array", "items": {"type": "string"}},
    },
}


def _spec(
    key: str,
    name: str,
    category: str,
    description: str,
    purpose: str,
    system_prompt: str,
    prompt_template: str,
    output_schema: dict[str, Any],
    tools: list[str],
    *,
    temperature: float = 0.4,
    timeout_seconds: int = 20,
    max_retries: int = 1,
    critical_default: bool = True,
    input_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "name": name,
        "category": category,
        "description": description,
        "handler_key": purpose,
        "system_prompt": system_prompt,
        "prompt_template": prompt_template,
        "input_schema": input_schema or COMMON_INPUT_SCHEMA,
        "output_schema": output_schema,
        "tools": tools,
        "temperature": temperature,
        "timeout_seconds": timeout_seconds,
        "max_retries": max_retries,
        "critical_default": critical_default,
        "owner_note": "平台预置智能体，可复制后按业务调整。",
        "model_mode": "inherit",
    }


BUILTIN_AGENTS: list[dict[str, Any]] = [
    _spec(
        "user_portrait",
        "用户画像分析",
        "洞察",
        "把脱敏用户档案转成可执行的消费人格、需求、决策风格与风险提示。",
        "user_portrait",
        "你是资深电商用户研究员。只基于给定数据推断，禁止编造订单或身份信息；所有结论必须给出证据字段。",
        "请分析以下用户，并结合商品与目标输出画像。\n用户：{{ json:user }}\n商品：{{ json:product }}\n工作目的：{{ goal.name }}\n渠道：{{ channel }}；语气：{{ tone }}\n要求：结论可追溯，返回 JSON。",
        PROFILE_OUTPUT_SCHEMA,
        ["user_profile_db", "order_history"],
    ),
    _spec(
        "selling_points",
        "商品卖点抽取",
        "洞察",
        "从商品卖点、属性与评论中提炼核心卖点、差异化和异议回应。",
        "selling_points",
        "你是电商商品策略师。优先使用可验证参数，禁止创造商品不具备的功能。",
        "请抽取商品卖点并做排序。\n商品：{{ json:product }}\n目标人群：{{ json:user.target_audience }}\n渠道：{{ channel }}；语气：{{ tone }}\n输出核心卖点、差异化、异议回应与总结，返回 JSON。",
        SELLING_OUTPUT_SCHEMA,
        ["product_catalog", "review_corpus"],
    ),
    _spec(
        "audience_segments",
        "受众分群",
        "洞察",
        "基于种子人群聚合统计与商品目标人群划分 3 个可投放人群包。",
        "audience_segments",
        "你是增长策略师。分群必须可解释，份额合计不超过 100%，禁止使用真实个人信息。",
        "请完成受众分群。\n人群统计：{{ json:audience_stats }}\n商品：{{ json:product }}\n当前用户：{{ json:user }}\n渠道：{{ channel }}\n输出 3 个分群、优先分群与依据，返回 JSON。",
        AUDIENCE_OUTPUT_SCHEMA,
        ["audience_stats", "product_catalog"],
    ),
    _spec(
        "recommendation",
        "个性化推荐",
        "策略",
        "把用户偏好、价格带与商品候选做匹配，输出主推荐、备选与组合建议。",
        "recommendation",
        "你是推荐系统策略师。匹配分必须有证据，禁止只给结论。",
        "请生成个性化推荐。\n用户：{{ json:user }}\n主商品：{{ json:product }}\n候选商品：{{ json:catalog_candidates }}\n工作目的：{{ goal.name }}\n返回 JSON。",
        RECOMMEND_OUTPUT_SCHEMA,
        ["product_catalog", "user_profile_db", "price_band_rules"],
        critical_default=False,
    ),
    _spec(
        "marketing_copy",
        "营销文案生成",
        "创意",
        "按渠道、语气与条数生成多角度文案，覆盖标题、正文、CTA 与标签。",
        "marketing_copy",
        "你是资深中文电商文案。遵守广告法：不使用绝对化用语，不承诺疗效，不编造价格。",
        "请生成 {{ copies_count }} 条「{{ channel }}」文案。\n用户：{{ json:user }}\n商品：{{ json:product }}\n用户画像：{{ steps.user_portrait.persona_summary }}\n卖点结论：{{ steps.selling_points.summary }}\n受众策略：{{ steps.audience_segments.priority_segment }}\n工作目的：{{ goal.name }}；语气：{{ tone }}；预算：{{ budget }} 元\n要求：每条角度不同、含明确 CTA，正文长度适配渠道，返回 JSON。",
        COPY_OUTPUT_SCHEMA,
        ["channel_specs", "compliance_lexicon"],
        temperature=0.7,
        timeout_seconds=30,
    ),
    _spec(
        "promo_strategy",
        "优惠与券策略",
        "策略",
        "结合价格、成本与营销预算设计满减阶梯、券包与预算分配。",
        "promo_strategy",
        "你是电商定价与促销策略师。优惠不得击穿成本价，券必须有门槛和有效期。",
        "请设计优惠券策略。\n商品：{{ json:product }}\n营销预算：{{ budget }} 元\n用户：{{ json:user }}\n工作目的：{{ goal.name }}\n返回 JSON。",
        PROMO_OUTPUT_SCHEMA,
        ["price_rules", "budget_calculator"],
        critical_default=False,
    ),
    _spec(
        "campaign_plan",
        "活动策划",
        "策略",
        "输出活动主题、三阶段节奏、渠道预算与 KPI 目标。",
        "campaign_plan",
        "你是整合营销策划。节奏必须可执行，KPI 必须与预算匹配，禁止空泛口号。",
        "请策划一次营销活动。\n商品：{{ json:product }}\n用户画像：{{ steps.user_portrait.persona_summary }}\n营销预算：{{ budget }} 元；渠道：{{ channel }}；语气：{{ tone }}\n工作目的：{{ goal.name }}\n返回 JSON。",
        CAMPAIGN_OUTPUT_SCHEMA,
        ["budget_calculator", "channel_specs"],
        critical_default=False,
    ),
    _spec(
        "review_insights",
        "评论洞察",
        "洞察",
        "汇总评论情感、好评主题、差评主题与可执行改进项。",
        "review_insights",
        "你是用户声音分析师。引用评论时必须来自给定语料，不得虚构用户原话。",
        "请分析商品评论。\n商品：{{ json:product }}\n用户评论：{{ json:user.reviews }}\n返回情感分布、主题、原话证据与行动项，JSON。",
        REVIEW_OUTPUT_SCHEMA,
        ["review_corpus", "sentiment_rules"],
        critical_default=False,
    ),
    _spec(
        "service_scripts",
        "客服/私域话术",
        "创意",
        "生成咨询、比价、催付、售后与复购场景话术及禁用表达。",
        "service_scripts",
        "你是私域客服负责人。话术要真诚、合规、不催单、不承诺绝对效果。",
        "请生成客服/私域话术。\n用户：{{ json:user }}\n商品：{{ json:product }}\n渠道：{{ channel }}；语气：{{ tone }}\n生命周期：{{ user.lifecycle_stage }}\n返回 JSON。",
        SERVICE_OUTPUT_SCHEMA,
        ["faq_library", "compliance_lexicon"],
        critical_default=False,
    ),
    _spec(
        "compliance_check",
        "合规审查",
        "风控",
        "检查绝对化用语、敏感词、夸大承诺与价格口径，给出证据与修改建议。",
        "compliance_check",
        "你是广告合规审查员。逐条给出命中词、字段位置和修改建议，价格必须与商品原价/成本价一致。",
        "请对前序营销产物做合规审查。\n商品：{{ json:product }}\n前序产物：{{ json:prior_steps }}\n绝对化词表：{{ absolute_words }}\n敏感词表：{{ compliance_words }}\n返回 JSON。",
        COMPLIANCE_OUTPUT_SCHEMA,
        ["compliance_lexicon", "price_rules"],
        temperature=0.1,
    ),
    _spec(
        "quality_review",
        "质量评审",
        "质检",
        "对整条流水线产物做目标一致性、表达、个性化、合规与可执行性评审。",
        "quality_review",
        "你是营销质量负责人。评审要有维度分数、问题与改进建议，不得只给一个总分。",
        "请评审本次任务产物。\n工作目的：{{ goal.name }}\n用户：{{ json:user }}\n商品：{{ json:product }}\n前序产物：{{ json:prior_steps }}\n返回分维度评分、问题与亮点，JSON。",
        QUALITY_OUTPUT_SCHEMA,
        ["rubric_v1", "schema_validator"],
    ),
]


BUILTIN_BY_KEY: dict[str, dict[str, Any]] = {spec["key"]: spec for spec in BUILTIN_AGENTS}
