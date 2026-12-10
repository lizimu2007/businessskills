"""Deterministic rule/template generators used by the Mock LLM.

Every generator derives its output from the actual user, product, goal and prior
step artifacts. Same input -> same output (reproducible); different input ->
different text, structure and numbers. No random module is used.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from ..compliance import scan_artifacts
from ..text_utils import (
    clip,
    count_words,
    overlap_ratio,
    stable_int,
    stable_pick,
)
from .validation import generate_value

ANGLES = ["痛点切入", "场景代入", "利益前置", "参数背书", "口碑证言", "稀缺紧迫", "身份认同", "对比测评"]

CHANNEL_SPECS: dict[str, dict[str, Any]] = {
    "小红书": {"title_max": 20, "body_min": 180, "body_max": 520, "cta": "点击左下角查看详情，评论区扣「清单」"},
    "抖音": {"title_max": 26, "body_min": 120, "body_max": 320, "cta": "点进主页看同款，购物车已挂好"},
    "微信": {"title_max": 28, "body_min": 240, "body_max": 700, "cta": "私信回复「想要」，领取专属方案"},
    "电商详情页": {"title_max": 36, "body_min": 300, "body_max": 900, "cta": "加入购物车，今日下单享首发礼"},
    "直播间": {"title_max": 22, "body_min": 160, "body_max": 440, "cta": "扣 1 锁定库存，三号链接直接拍"},
    "短信": {"title_max": 16, "body_min": 40, "body_max": 70, "cta": "回 T 退订，点击短链领取"},
}
DEFAULT_SPEC = CHANNEL_SPECS["小红书"]

CATEGORY_PROFILES: dict[str, dict[str, list[str]]] = {
    "美妆护肤": {
        "problems": ["换季泛红", "熬夜暗沉", "底妆卡粉", "干燥起皮"],
        "scenes": ["早八通勤前", "加班到深夜", "换季整理梳妆台", "周末约会前"],
        "benefits": ["稳定肤感", "提亮气色", "轻薄服帖", "减少负担"],
        "proof_points": ["成分表可溯源", "第三方斑贴测试", "真实用户 28 天反馈"],
        "complaints": ["香味偏重", "泵头难按压", "包装易留指纹"],
    },
    "咖啡饮品": {
        "problems": ["下午犯困", "外卖咖啡太甜", "办公室没有好咖啡", "早起来不及"],
        "scenes": ["午后三点开会前", "周末露营的清晨", "赶地铁的早晨", "深夜改方案"],
        "benefits": ["稳定提神", "口感干净", "低负担", "随时续杯"],
        "proof_points": ["产地批次可查", "烘焙日期新鲜", "SCA 杯测记录"],
        "complaints": ["苦味偏重", "挂耳滤纸易破", "价格略高"],
    },
    "家居生活": {
        "problems": ["出租屋没质感", "收纳越住越乱", "换季清洁难", "小户型局促"],
        "scenes": ["周末大扫除", "朋友来家里做客", "搬家第一晚", "睡前整理"],
        "benefits": ["空间更松弛", "打理更省心", "细节更体面", "日常更顺手"],
        "proof_points": ["材质检测报告", "承重实测", "十年家居供应链"],
        "complaints": ["安装说明简略", "颜色有色差", "边角需防磕碰"],
    },
    "运动户外": {
        "problems": ["久坐腰背紧", "跑步膝盖不适", "露营装备太重", "健身坚持不下来"],
        "scenes": ["下班后的夜跑", "周末近郊徒步", "居家 20 分钟训练", "长假露营"],
        "benefits": ["运动更轻松", "恢复更高效", "装备更轻量", "坚持更容易"],
        "proof_points": ["实验室缓震数据", "专业运动员试穿", "面料耐磨测试"],
        "complaints": ["尺码偏小", "初穿偏硬", "收纳袋偏薄"],
    },
    "数码配件": {
        "problems": ["桌面线材凌乱", "续航焦虑", "多设备切换麻烦", "出差携带累赘"],
        "scenes": ["居家办公", "高铁出差", "咖啡馆赶稿", "夜间床头充电"],
        "benefits": ["效率更高", "桌面更清爽", "携带更轻", "连接更稳"],
        "proof_points": ["协议兼容实测", "温控曲线记录", "一年只换不修"],
        "complaints": ["指示灯偏亮", "充电略发热", "说明书英文偏多"],
    },
    "食品健康": {
        "problems": ["早餐凑合", "下午容易饿", "控糖不知怎么吃", "加班没胃口"],
        "scenes": ["匆忙的早高峰", "下午茶时间", "健身后补充", "深夜加班"],
        "benefits": ["饱腹更久", "配料更干净", "吃起来更方便", "负担更小"],
        "proof_points": ["配料表公开", "每批次检测", "低 GI 认证"],
        "complaints": ["口感偏淡", "独立包装偏小", "冲泡需搅拌"],
    },
}
DEFAULT_PROFILE = {
    "problems": ["选择成本高", "使用体验不稳定", "预算有限"],
    "scenes": ["日常通勤", "周末休闲", "节日送礼"],
    "benefits": ["更省心", "更有质感", "更划算"],
    "proof_points": ["真实用户反馈", "参数实测", "品牌售后保障"],
    "complaints": ["包装一般", "物流偏慢", "说明不够清晰"],
}

LIFECYCLE_PHRASES = {
    "潜客": ["第一次了解", "还在观望", "先做功课"],
    "新客": ["首单刚完成", "刚开始体验", "新手期"],
    "活跃": ["一直在复购", "最近的常用款", "持续在用"],
    "沉睡": ["好久没见你下单", "距离上次购买有一阵了", "欢迎回来看看"],
    "流失": ["重新认识一下", "这次为你留了专属理由", "想把体验重新做好"],
    "高价值": ["作为长期会员", "你一直偏爱的品质线", "老朋友专属"],
}

PRICE_PHRASES = {
    "低": ["百元内就能拿下", "学生党友好", "性价比路线"],
    "中": ["中端价位", "一杯咖啡钱的升级", "品质与预算平衡"],
    "中高": ["轻奢质感", "进阶体验", "值得对自己好一点"],
    "高": ["高端线", "长期主义的选择", "把预算花在质感上"],
}

LIFE_INSIGHT = {
    "潜客": "处于信息收集期，核心是降低决策风险，适合用对比与实测内容建立信任。",
    "新客": "刚完成首单，处于体验验证期，重点是使用引导与第二单钩子。",
    "活跃": "已有稳定复购，适合做品类扩展与会员权益加深。",
    "沉睡": "活跃度下滑，需要唤醒理由与低门槛回归权益。",
    "流失": "信任受损或需求转移，应先用服务与诚意修复，再谈转化。",
    "高价值": "高贡献人群，重视专属感与稀缺权益，价格敏感度较低。",
}


def context_seed(agent_key: str, ctx: dict[str, Any]) -> str:
    material = {
        "agent": agent_key,
        "user": (ctx.get("user") or {}).get("id"),
        "product": (ctx.get("product") or {}).get("id"),
        "channel": ctx.get("channel"),
        "tone": ctx.get("tone"),
        "goal": (ctx.get("goal") or {}).get("key"),
        "prior": sorted((ctx.get("prior_steps") or {}).keys()),
    }
    raw = json.dumps(material, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _u(ctx: dict[str, Any]) -> dict[str, Any]:
    return ctx.get("user") or {}


def _p(ctx: dict[str, Any]) -> dict[str, Any]:
    return ctx.get("product") or {}


def _params(ctx: dict[str, Any]) -> dict[str, Any]:
    return ctx.get("params") or {}


def _profile(ctx: dict[str, Any]) -> dict[str, list[str]]:
    category = _p(ctx).get("category", "")
    return CATEGORY_PROFILES.get(category, DEFAULT_PROFILE)


def _tags(user: dict[str, Any]) -> list[str]:
    return [tag for tag in (user.get("tags") or []) if tag]


def _sps(product: dict[str, Any]) -> list[str]:
    sps = [sp for sp in (product.get("selling_points") or []) if sp]
    return sps or ["品质稳定", "售后有保障", "日常好用"]


def _price_band(ctx: dict[str, Any]) -> str:
    user_band = _u(ctx).get("price_band") or "中"
    return user_band if user_band in PRICE_PHRASES else "中"


def _lifecycle(ctx: dict[str, Any]) -> str:
    stage = _u(ctx).get("lifecycle_stage") or "活跃"
    return stage if stage in LIFECYCLE_PHRASES else "活跃"


def _prior(ctx: dict[str, Any]) -> dict[str, Any]:
    return ctx.get("prior_steps") or {}


def find_copies(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    prior = _prior(ctx)
    candidates = []
    for artifact in prior.values():
        if isinstance(artifact, dict) and isinstance(artifact.get("copies"), list):
            candidates.append(artifact["copies"])
    return candidates[-1] if candidates else []


def _short_title(product: dict[str, Any], limit: int = 14) -> str:
    title = product.get("title") or "这款好物"
    return title if len(title) <= limit else title[:limit]


def _fit_body(parts: list[str], spec: dict[str, Any], filler: list[str]) -> str:
    body = "".join(parts)
    index = 0
    while len(body) < spec["body_min"] and filler:
        body += filler[index % len(filler)]
        index += 1
    return body[: spec["body_max"]]


def mock_user_portrait(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    user = _u(ctx)
    product = _p(ctx)
    tags = _tags(user)
    tags_text = "、".join(tags[:3]) or "品质生活"
    lifecycle = _lifecycle(ctx)
    stage_phrase = stable_pick(LIFECYCLE_PHRASES[lifecycle], context_seed("profile", ctx))
    persona_name = f"{tags[0] if tags else '理性悦己'}·{lifecycle}型"
    price_band = _price_band(ctx)
    avg_order = float(user.get("avg_order_value") or 0)
    power_level = "高" if price_band in {"高", "中高"} or avg_order >= 500 else "中"
    if avg_order < 150 and price_band == "低":
        power_level = "价格敏感"
    core_needs = [
        f"{_profile(ctx)['benefits'][0]}：{product.get('title', '商品')}需要解决的第一诉求",
        f"{tags[0] if tags else '品质'}相关的可信证据，而不是泛泛而谈的形容词",
        f"{product.get('category', '品类')}在{ctx.get('channel', '内容场')}里的真实使用场景",
    ]
    return {
        "persona_name": persona_name,
        "persona_summary": (
            f"{user.get('city_tier', '二线')}{user.get('city', '')}的{user.get('age', 30)}岁"
            f"{user.get('gender', '用户')}，{stage_phrase}，偏好{('、'.join((user.get('preferred_categories') or [])[:2])) or product.get('category', '')}。"
            f"标签为{tags_text}，价格带偏{price_band}，当前任务是「{ctx.get('goal', {}).get('name', '营销')}」。"
        ),
        "lifecycle_insight": LIFE_INSIGHT.get(lifecycle, LIFE_INSIGHT["活跃"]),
        "consumption_power": {
            "level": power_level,
            "reason": f"历史客单价 ¥{avg_order:.0f}，累计消费 ¥{float(user.get('total_spend') or 0):.0f}，价格带 {price_band}",
            "evidence": [
                f"orders_count={user.get('orders_count', 0)}",
                f"avg_order_value={avg_order:.1f}",
                f"price_band={price_band}",
            ],
        },
        "core_needs": core_needs,
        "decision_style": stable_pick(
            [
                "先看真实测评与差评，再对比价格，最后才下单",
                "认准熟悉品牌，看到明确权益会快速决策",
                "容易被场景内容打动，但会核对成分/参数",
                "重视服务与售后，愿意为省心支付溢价",
            ],
            context_seed("decision", ctx),
        ),
        "preferred_angle": stable_pick(
            ["证据先行，再给情绪价值", "先共情场景，再落到具体利益", "用对比降低决策成本", "强调专属感与服务承诺"],
            context_seed("angle", ctx),
        ),
        "risk_flags": [
            flag
            for flag in [
                "未授权营销触达" if not user.get("consent_marketing", True) else "",
                f"超过 {user.get('last_active_days', 0)} 天未活跃" if int(user.get("last_active_days") or 0) > 45 else "",
                "价格敏感，避免高频促销打扰" if power_level == "价格敏感" else "",
            ]
            if flag
        ]
        or ["无明显风险，可正常触达"],
        "evidence": [
            {
                "field": "tags",
                "value": tags_text,
                "insight": f"画像标签指向「{tags[0] if tags else '品质'}」内容偏好",
            },
            {
                "field": "lifecycle_stage",
                "value": lifecycle,
                "insight": LIFE_INSIGHT.get(lifecycle, ""),
            },
            {
                "field": "preferred_categories",
                "value": "、".join(user.get("preferred_categories") or []),
                "insight": "偏好类目与本次商品类目的匹配度决定推荐优先级",
            },
            {
                "field": "price_band",
                "value": price_band,
                "insight": PRICE_PHRASES[price_band][0],
            },
        ],
        "confidence": round(0.78 + stable_int(context_seed("confidence", ctx), 12) / 100, 2),
    }


def mock_selling_points(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    profile = _profile(ctx)
    sps = _sps(product)
    attributes = product.get("attributes") or {}
    attr_items = [f"{key} {value}" for key, value in list(attributes.items())[:4]]
    core = []
    for index, sp in enumerate(sps[:4]):
        core.append(
            {
                "point": sp,
                "evidence": attr_items[index] if index < len(attr_items) else f"商品页卖点：{sp}",
                "priority": index + 1,
                "proof": stable_pick(profile["proof_points"], f"{context_seed('proof', ctx)}:{index}"),
            }
        )
    return {
        "core_selling_points": core,
        "differentiators": [
            f"同价位对比中，{sps[0]}是最容易被感知的差异点",
            f"{product.get('brand', '品牌')}把{profile['benefits'][0]}做成了可验证的标准",
            "从场景出发解释参数，而不是堆砌术语",
        ],
        "objection_handling": [
            {
                "objection": f"{product.get('category', '品类')}是不是智商税？",
                "response": f"用{profile['proof_points'][0]}和可复现的参数解释，不一味强调效果。",
            },
            {
                "objection": f"价格 {float(product.get('price') or 0):.0f} 元值不值？",
                "response": f"拆解单次使用成本，并与{profile['benefits'][1]}的长期收益对比。",
            },
            {
                "objection": "和我现在用的有什么区别？",
                "response": f"聚焦「{sps[-1]}」这一个差异点，给出可感知的对比场景。",
            },
        ],
        "summary": f"围绕「{sps[0]}」建立核心记忆点，用 3 个证据和 3 个异议回应支撑，避免形容词堆砌。",
    }


def mock_audience_segments(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    user = _u(ctx)
    product = _p(ctx)
    stats = ctx.get("audience_stats") or {}
    seed = context_seed("audience", ctx)
    categories = product.get("category", "品类")
    names = [
        f"{categories}精致悦己型",
        "理性比价决策型",
        "场景刚需补货型",
        "礼赠表达型",
        "尝鲜探索型",
    ]
    weights = [34 + stable_int(seed + "a", 11), 25 + stable_int(seed + "b", 8), 21 + stable_int(seed + "c", 7)]
    total = sum(weights)
    shares = [round(w / total * 100, 1) for w in weights]
    shares[-1] = round(100 - sum(shares[:-1]), 1)
    angles = [
        "用真实使用场景降低决策门槛",
        "用价格拆解与对比表降低比价成本",
        "用补货提醒与组合装提升客单",
        "用礼赠场景与包装质感提升溢价",
        "用新品首发与限量体验制造新鲜感",
    ]
    segments = [
        {
            "name": names[index],
            "share": shares[index],
            "description": (
                f"以{['一二线', '新一线', '二三线'][index % 3]}为主，"
                f"关注{stable_pick(_profile(ctx)['benefits'], seed + str(index))}，"
                f"价格敏感度{'低' if index == 0 else '中' if index == 1 else '高'}。"
            ),
            "message_angle": angles[index],
            "channels": [ctx.get("channel", "小红书"), "私域社群"] if index != 1 else ["电商详情页", "搜索广告"],
        }
        for index in range(3)
    ]
    top_tags = stats.get("top_tags") or _tags(user) or ["品质生活"]
    return {
        "segments": segments,
        "priority_segment": segments[0]["name"],
        "insight": (
            f"结合 {stats.get('sample_size', len(stats.get('top_tags') or [])) or '样本'} 条画像，"
            f"「{segments[0]['name']}」贡献最大，但「{segments[1]['name']}」的比价内容更容易带来转化。"
            f"本次用户属于「{_lifecycle(ctx)}」阶段，优先用{angles[0]}沟通。"
        ),
        "stats_basis": {
            "sample_size": stats.get("sample_size", 0),
            "top_tags": top_tags[:5],
            "lifecycle_distribution": stats.get("lifecycle_distribution", {}),
            "city_tier_distribution": stats.get("city_tier_distribution", {}),
        },
    }


def _match_score(product: dict[str, Any], user: dict[str, Any]) -> tuple[int, list[str]]:
    score = 48
    evidence: list[str] = []
    if product.get("category") in (user.get("preferred_categories") or []):
        score += 18
        evidence.append(f"偏好类目命中：{product.get('category')}")
    price = float(product.get("price") or 0)
    band = "低" if price < 120 else "中" if price < 400 else "中高" if price < 1000 else "高"
    if band == user.get("price_band"):
        score += 14
        evidence.append(f"价格带匹配：{band}")
    else:
        evidence.append(f"价格带存在偏差：商品 {band} vs 用户 {user.get('price_band')}")
    overlap = overlap_ratio(user.get("tags") or [], " ".join(product.get("target_audience") or []))
    score += int(overlap * 12)
    if overlap:
        evidence.append(f"人群标签重叠度 {overlap:.0%}")
    if float(product.get("rating") or 0) >= 4.8:
        score += 5
        evidence.append(f"评分 {product.get('rating')}，口碑支撑强")
    if (user.get("lifecycle_stage") or "") in {"活跃", "高价值", "新客"}:
        score += 6
        evidence.append("生命周期适合承接该商品")
    return max(35, min(97, score)), evidence


def mock_recommendation(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    user = _u(ctx)
    score, evidence = _match_score(product, user)
    candidates = ctx.get("catalog_candidates") or []
    alternatives = []
    for item in candidates[:2]:
        alt_score = max(40, score - 8 - stable_int(f"{item.get('id')}:{context_seed('rec', ctx)}", 9))
        alternatives.append(
            {
                "product_id": item.get("id"),
                "title": item.get("title"),
                "match_score": alt_score,
                "reason": f"同为{item.get('category', '')}，价格 {float(item.get('price') or 0):.0f} 元，适合作为对比或搭配选项。",
            }
        )
    return {
        "primary_recommendation": {
            "product_id": product.get("id"),
            "title": product.get("title"),
            "match_score": score,
            "reason": (
                f"{user.get('city_tier', '')}{_lifecycle(ctx)}用户偏好「{product.get('category')}」，"
                f"商品核心卖点「{_sps(product)[0]}」与画像需求匹配。"
            ),
            "evidence": evidence,
        },
        "alternatives": alternatives,
        "bundle_suggestion": {
            "items": [product.get("title", "主商品")]
            + [item.get("title", "") for item in candidates[:1]],
            "rationale": f"以主商品带出一件{item.get('category', '关联品类') if candidates else '关联品类'}，用组合优惠把客单提升约 18%。",
        },
        "next_best_action": stable_pick(
            [
                "先发一条场景化种草内容，再对高意向人群投放优惠券",
                "用私域 1v1 发送专属对比清单，48 小时内跟进",
                "在详情页首屏加入个性化推荐理由，降低跳出",
            ],
            context_seed("nba", ctx),
        ),
    }


def _copy_body(
    ctx: dict[str, Any],
    index: int,
    *,
    angle: str,
    spec: dict[str, Any],
    seed: str,
) -> dict[str, str]:
    user = _u(ctx)
    product = _p(ctx)
    profile = _profile(ctx)
    sps = _sps(product)
    tags = _tags(user) or ["品质生活"]
    lifecycle = _lifecycle(ctx)
    life_phrase = LIFECYCLE_PHRASES[lifecycle][index % len(LIFECYCLE_PHRASES[lifecycle])]
    price_phrase = PRICE_PHRASES[_price_band(ctx)][index % len(PRICE_PHRASES[_price_band(ctx)])]
    category = product.get("category", "好物")
    benefit = profile["benefits"][index % len(profile["benefits"])]
    problem = profile["problems"][index % len(profile["problems"])]
    scene = profile["scenes"][index % len(profile["scenes"])]
    proof = profile["proof_points"][index % len(profile["proof_points"])]
    sp = sps[index % len(sps)]
    sp2 = sps[(index + 1) % len(sps)]
    brand = product.get("brand", "")
    title_core = _short_title(product, 12)
    price = float(product.get("price") or 0)
    tag = tags[index % len(tags)]
    variant = stable_int(f"{seed}:{angle}:{index}", 997)

    openings = {
        "痛点切入": [
            f"如果你也总是被「{problem}」困住，这条就是写给你的。",
            f"「{problem}」不是矫情，是{tag}日常里真实存在的摩擦。",
            f"先说句实话：我也被「{problem}」劝退过好几次。",
        ],
        "场景代入": [
            f"{scene}，{tag}的我最需要的就是一份不费力的{benefit}。",
            f"把镜头拉到{scene}：手边如果有{title_core}，节奏会顺很多。",
            f"最近{life_phrase}，{scene}成了我最常想起{category}的时刻。",
        ],
        "利益前置": [
            f"先把结论放前面：{price_phrase}，还能把「{benefit}」这件事做成日常。",
            f"不绕弯子：想要{benefit}又不想加预算，{price_phrase}可以先看这一款。",
            f"如果你只关心值不值：{price:.0f} 元换{benefit}，答案在这几个细节里。",
        ],
        "参数背书": [
            f"别只看广告词，{brand}{category}这次把「{sp}」写进了参数里。",
            f"我特意翻了资料：{sp}不是口号，{proof}能对上。",
            f"把参数摊开讲：{sp2}和{sp}，是这款和同价位拉开差距的地方。",
        ],
        "口碑证言": [
            f"最近后台被问最多的就是这个{category}，很多{tag}用户都在回购。",
            f"翻了几十条评价，夸得最集中的不是包装，而是「{sp}」。",
            f"{tag}群里讨论度最高的{category}，真实反馈比广告更有参考价值。",
        ],
        "稀缺紧迫": [
            f"这波库存不多，适合一直在等{category}好价的{tag}用户。",
            f"不是催你买，是这批{category}的库存确实见底了。",
            f"如果你已经观望很久，这次的价格和赠品组合值得看一眼。",
        ],
        "身份认同": [
            f"{tag}的快乐，懂的人自然懂：不是跟风，是把{benefit}用成习惯。",
            f"有些{category}不是为了发朋友圈，是为了让自己在{scene}更从容。",
            f"对{tag}来说，选{category}其实是在选一种更省心的日常。",
        ],
        "对比测评": [
            f"同价位试了几款{category}，最后留下的还是{title_core}。",
            f"横向对比了三个品牌，{sp}这一项把差距拉开了。",
            f"买前我列了五个对比维度，最后只剩两个决定下单的理由。",
        ],
    }
    opening = stable_pick(openings.get(angle, openings["痛点切入"]), f"{seed}:open:{index}")

    middle_bank = {
        "痛点切入": [
            f"我的感受是：{life_phrase}，变化不是一夜之间的，而是{benefit}慢慢稳定。{sp}和{sp2}对应的正是{scene}里的具体麻烦。",
            f"真正用下来，{sp}解决的不是「有没有效果」，而是{scene}时不用再临时找替代方案。{sp2}则让{benefit}更容易坚持。",
            f"之前我也怀疑{category}是不是都差不多，直到把「{sp}」放进{scene}连续用了一段时间，才发现差异在细节。",
        ],
        "场景代入": [
            f"{scene}最怕的是手忙脚乱，{sp}让我少了一个步骤；{sp2}则让{benefit}更稳定。{life_phrase}，这点很重要。",
            f"我把它放在{scene}的固定位置，顺手就能用。感受最明显的是{benefit}，其次是{sp2}带来的省心。",
            f"如果你也常在{scene}临时抱佛脚，{sp}和{benefit}会比参数表更直观。",
        ],
        "利益前置": [
            f"拆开看，{sp}负责把体验拉稳，{sp2}负责把{benefit}做得更持久。{life_phrase}，这个组合比单点升级更实用。",
            f"同样的预算，有人买包装，有人买{benefit}。这款把成本花在{sp}上，日常使用频率会告诉你值不值。",
            f"{price_phrase}，但{sp}没有缩水。对{tag}来说，这是少交学费的一种选法。",
        ],
        "参数背书": [
            f"{proof}是我愿意相信它的原因。{sp2}听起来抽象，放到{scene}里就变成{benefit}。",
            f"参数之外，我更在意{sp}在{scene}里的表现。{life_phrase}，它没有让我失望。",
            f"把「{sp}」和「{sp2}」放在一起看，就能理解为什么它敢把{benefit}写进主张。",
        ],
        "口碑证言": [
            f"高频出现的评价是「{benefit}」，其次才是{sp}。{life_phrase}，我更看重这种长期反馈。",
            f"有用户提到{sp2}，也有人说{price_phrase}。把两类声音放在一起，结论反而更清楚。",
            f"差评没有被藏起来，主要集中在使用习惯；但{sp}本身的口碑是稳的。",
        ],
        "稀缺紧迫": [
            f"{sp}和{sp2}都不是随时能补到的组合。{life_phrase}，如果你本来就缺一件{category}，现在比临时买更从容。",
            f"库存紧的时候最容易冲动，所以我更建议先确认{benefit}是不是你真正需要的，再决定要不要入。",
            f"这波权益适合已经做过功课的人。{sp}是核心，{sp2}是加分项，{price_phrase}。",
        ],
        "身份认同": [
            f"我更愿意把{category}当成日常的一部分，而不是一次性的仪式感。{sp}让{benefit}变得可持续。",
            f"{life_phrase}，对{tag}来说，{sp2}这种细节比夸张的宣传更有说服力。",
            f"选它不是因为别人都在买，而是{sp}刚好对上了我在{scene}的需求。",
        ],
        "对比测评": [
            f"对比下来，A 赢在包装，B 赢在价格，但{sp}和{sp2}同时做到位的只有它。",
            f"我把{benefit}拆成三个可观察指标，{sp}是唯一三项都稳定的。{life_phrase}，这个结论没变。",
            f"同价位常见的取舍是「要么温和要么有效」，{sp}让这个取舍没那么难受。",
        ],
    }
    middle = stable_pick(middle_bank.get(angle, middle_bank["痛点切入"]), f"{seed}:mid:{index}")

    proof_bank = [
        f"看过{proof}，也翻了不少真实评价，才敢把「{sp}」讲得这么具体。",
        f"我特意核对了{proof}，再加上{life_phrase}的实际体验，才决定留下它。",
        f"不是只看一面之词：{proof}、真实评价和{scene}里的表现，三件事对得上。",
        f"{proof}是底线，{sp2}是惊喜。{life_phrase}，这种组合很少见。",
    ]
    proof_sentence = stable_pick(proof_bank, f"{seed}:proof:{index}")

    close_bank = [
        f"如果你也在{problem}和预算之间犹豫，{price_phrase}可以先从小规格试起。",
        f"不用急着囤，先确认{benefit}是不是你的刚需；合适再回来，{price_phrase}。",
        f"我的建议是：先看{sp}是不是你真正在意的点，再决定要不要为{sp2}多付一点。",
        f"把这篇当成一份对比清单就好，{price_phrase}，适合再入手。",
        f"如果你也处在{life_phrase}的阶段，这款{category}值得放进候选清单。",
    ]
    close = stable_pick(close_bank, f"{seed}:close:{index}")

    filler_bank = [
        f"对我来说，{category}最重要的不是堆料，而是每天愿意顺手拿起来。",
        f"{tag}用户会在意的细节，它基本都照顾到了。",
        f"预算 {price:.0f} 元这个位置，能把{benefit}做到位已经不容易。",
        f"这次的关键词是「{sp}」，用一句话说就是：{benefit}不需要被提醒。",
        f"使用门槛不高，第一次接触{category}的人也能快速上手。",
        f"我更在意长期体验，短期的新鲜感反而排在后面。",
        f"如果只能保留一个卖点，我会选「{sp}」，因为它每天都在被验证。",
        f"包装和细节不抢戏，但放在{scene}里很协调。",
        f"对预算敏感的人，可以先把{sp2}和同价位产品横向比一比。",
        f"它没有试图讨好所有人，这一点反而让我更放心。",
        f"{life_phrase}，我越来越看重「少折腾」这件事。",
        f"如果你已经有同类产品，不必重复购买；缺的正是{sp}时再考虑。",
    ]
    offset = stable_int(f"{seed}:filler:{index}", len(filler_bank))
    filler = filler_bank[offset:] + filler_bank[:offset]

    if ctx.get("channel") == "短信":
        body = f"【{brand}】{tag}专属：{title_core}，{price:.0f}元，{sp}。{spec['cta']}"
        return {"body": body[: spec["body_max"]], "opening": opening}

    body = _fit_body([opening, middle, proof_sentence, close], spec, filler)
    return {"body": body, "opening": opening}


def mock_marketing_copy(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    user = _u(ctx)
    product = _p(ctx)
    channel = ctx.get("channel", "小红书")
    spec = CHANNEL_SPECS.get(channel, DEFAULT_SPEC)
    count = max(1, min(12, int(_params(ctx).get("copies_count") or 5)))
    seed = context_seed("copy", ctx)
    tags = _tags(user) or ["品质生活"]
    sps = _sps(product)
    profile = _profile(ctx)
    band = _price_band(ctx)
    copies = []
    used_sps: set[str] = set()
    for index in range(count):
        angle = ANGLES[index % len(ANGLES)]
        sp = sps[index % len(sps)]
        used_sps.add(sp)
        tag = tags[index % len(tags)]
        title_options = [
            f"{tag}的{profile['benefits'][index % len(profile['benefits'])]}，终于有解了",
            f"{_short_title(product, 10)}｜{sp}",
            f"{_lifecycle(ctx)}别急着买，先看这{index + 2}点",
            f"{band}预算的{product.get('category', '好物')}，值不值？",
            f"{product.get('brand', '')}{product.get('category', '')}，把{profile['benefits'][index % len(profile['benefits'])]}做成日常",
            f"{_short_title(product, 8)}实测：{sp}不是说说而已",
        ]
        title = title_options[index % len(title_options)]
        if len(title) > spec["title_max"]:
            title = title[: spec["title_max"] - 1] + "…"
        body_info = _copy_body(ctx, index, angle=angle, spec=spec, seed=seed)
        cta = spec["cta"] if index % 3 else "收藏这篇，按清单一步步来"
        hashtags = [f"#{product.get('category', '好物')}", f"#{tag}", f"#{product.get('brand', '品牌')}"]
        if index % 2 == 0:
            hashtags.append(f"#{_lifecycle(ctx)}必看")
        copies.append(
            {
                "id": f"copy_{index + 1}",
                "angle": angle,
                "title": title,
                "body": body_info["body"],
                "cta": cta,
                "hashtags": hashtags,
                "channel": channel,
                "word_count": count_words(body_info["body"]),
                "evidence": f"命中画像标签「{tag}」与生命周期「{_lifecycle(ctx)}」",
            }
        )
    return {
        "copies": copies,
        "selling_points_used": [sp for sp in sps if sp in used_sps] or sps[:2],
        "channel_spec": spec,
        "notes": f"按「{channel}」的标题与正文长度约束生成 {count} 条，角度轮换覆盖：{'、'.join(ANGLES[: min(count, len(ANGLES))])}。",
    }


def mock_promo_strategy(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    params = _params(ctx)
    price = float(product.get("price") or 199)
    budget = float(params.get("budget") or 5000)
    seed = context_seed("promo", ctx)
    discount_a = max(5, round(price * 0.08))
    discount_b = max(10, round(price * 0.15))
    discount_c = max(15, round(price * 0.22))
    return {
        "strategy_name": f"{product.get('category', '品类')}三段式价格阶梯",
        "discount_type": "满减 + 券 + 限时秒杀组合",
        "tiers": [
            {
                "threshold": round(price, 0),
                "discount": f"立减 {discount_a} 元",
                "description": f"单件尝鲜价，适合{_lifecycle(ctx)}低门槛首单",
            },
            {
                "threshold": round(price * 1.8, 0),
                "discount": f"立减 {discount_b} 元",
                "description": "双件组合，提升客单与使用周期",
            },
            {
                "threshold": round(price * 2.6, 0),
                "discount": f"立减 {discount_c} 元",
                "description": "囤货/礼赠场景，配合会员积分",
            },
        ],
        "coupon_plan": [
            {
                "name": "新客首单券",
                "face_value": discount_a,
                "condition": f"满 {round(price):.0f} 元可用",
                "quota": 300,
                "channel": ctx.get("channel", "小红书"),
            },
            {
                "name": "会员专享券",
                "face_value": discount_b,
                "condition": f"满 {round(price * 1.8):.0f} 元可用",
                "quota": 150,
                "channel": "微信",
            },
            {
                "name": "限时秒杀券",
                "face_value": discount_c,
                "condition": f"满 {round(price * 2.6):.0f} 元可用",
                "quota": 50,
                "channel": "直播间",
            },
        ],
        "budget_allocation": [
            {"item": "内容种草", "amount": round(budget * 0.4, 0), "percent": 40},
            {"item": "短视频/直播", "amount": round(budget * 0.3, 0), "percent": 30},
            {"item": "私域触达", "amount": round(budget * 0.2, 0), "percent": 20},
            {"item": "优惠补贴", "amount": round(budget * 0.1, 0), "percent": 10},
        ],
        "expected_uplift": round(12 + stable_int(seed, 16) + len(_sps(product)), 1),
        "guardrails": [
            f"最低到手价不低于成本价上浮 15%" if product.get("cost") else "所有优惠需在详情页明确门槛与有效期",
            "同一用户 30 天内仅可领取一次新客券",
            "秒杀库存与主库存分离，避免超卖",
        ],
        "rationale": (
            f"商品价格 {price:.0f} 元、营销预算 {budget:.0f} 元，"
            f"用{discount_a}元低门槛券拉新，再用组合满减提升客单，预算的 10% 用于补贴，避免伤害价格体系。"
        ),
    }


def mock_campaign_plan(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    params = _params(ctx)
    budget = float(params.get("budget") or 5000)
    seed = context_seed("campaign", ctx)
    roi = round(2.6 + stable_int(seed, 18) / 10, 1)
    gmv = round(budget * roi, 0)
    channel = ctx.get("channel", "小红书")
    return {
        "campaign_name": f"{product.get('title', '新品')}「{stable_pick(['把日常过成样本', '一次就好', '让好东西被看见', '轻盈升级'], seed)}」主题战役",
        "big_idea": f"用「{_sps(product)[0]}」作为唯一记忆锚点，把{product.get('category', '品类')}从参数竞争拉回真实生活场景。",
        "phases": [
            {
                "phase": "预热期",
                "days": "D-5 ~ D-3",
                "actions": [
                    f"发布 3 条{channel}场景种草，埋设「{_sps(product)[0]}」关键词",
                    "私域社群发起「最想解决的麻烦」投票，沉淀 UGC 素材",
                ],
                "kpi": "内容互动率 ≥ 4%，私域触达打开率 ≥ 35%",
            },
            {
                "phase": "爆发期",
                "days": "D-2 ~ D-1",
                "actions": [
                    "直播间首发，前 30 分钟专属券 + 限量赠品",
                    f"投放放大表现最好的 2 条素材，预算 {budget * 0.4:.0f} 元",
                ],
                "kpi": f"支付转化率 ≥ 2.8%，GMV 目标 {gmv * 0.55:.0f} 元",
            },
            {
                "phase": "返场期",
                "days": "D+1 ~ D+3",
                "actions": [
                    "晒单征集 + 复购券，沉淀好评素材",
                    "对加购未支付人群做 1v1 提醒，避免过度打扰",
                ],
                "kpi": "复购率 ≥ 12%，退货率 ≤ 6%",
            },
        ],
        "channel_mix": [
            {"channel": channel, "budget": round(budget * 0.4, 0), "role": "种草与素材测试"},
            {"channel": "直播间", "budget": round(budget * 0.3, 0), "role": "集中转化"},
            {"channel": "微信", "budget": round(budget * 0.2, 0), "role": "私域复购与客服"},
            {"channel": "电商详情页", "budget": round(budget * 0.1, 0), "role": "承接搜索与比价"},
        ],
        "kpi_targets": {
            "gmv": gmv,
            "roi": roi,
            "conversion_rate": round(1.8 + stable_int(seed + "cvr", 14) / 10, 1),
        },
        "risks": [
            "首发库存不足会导致流量浪费，需锁定安全库存",
            "过度承诺效果会引发售后与合规风险，素材需过审",
            "私域触达频次需控制，避免用户退订",
        ],
    }


def mock_review_insights(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    profile = _profile(ctx)
    rating = float(product.get("rating") or 4.7)
    samples = product.get("review_samples") or []
    pos = max(60, min(94, int((rating - 3) / 2 * 100)))
    neutral = max(4, int((100 - pos) * 0.6))
    neg = max(1, 100 - pos - neutral)
    positive_samples = [s for s in samples if int(s.get("rating") or 5) >= 4]
    negative_samples = [s for s in samples if int(s.get("rating") or 5) <= 3]
    jokes = profile["complaints"]
    return {
        "sentiment": {"positive": pos, "neutral": neutral, "negative": neg},
        "praise_topics": [
            {
                "topic": _sps(product)[0],
                "mention": 46 + stable_int(context_seed("praise", ctx), 18),
                "quote": (positive_samples[0].get("text") if positive_samples else f"{_sps(product)[0]}确实能感受到，日常用着顺手。"),
            },
            {
                "topic": "使用体验/质感",
                "mention": 32 + stable_int(context_seed("praise2", ctx), 14),
                "quote": (positive_samples[1].get("text") if len(positive_samples) > 1 else "包装和质感比预期好，送人也不失礼。"),
            },
            {
                "topic": "物流与包装",
                "mention": 18 + stable_int(context_seed("praise3", ctx), 10),
                "quote": "发货快，包装没有磕碰，开箱体验不错。",
            },
        ],
        "complaint_topics": [
            {
                "topic": jokes[0],
                "mention": 6 + stable_int(context_seed("bad1", ctx), 8),
                "quote": (negative_samples[0].get("text") if negative_samples else f"整体不错，就是{jokes[0]}这点希望改进。"),
                "suggestion": f"在详情页提前说明{jokes[0]}，并在客服话术中准备解释。",
            },
            {
                "topic": jokes[1],
                "mention": 4 + stable_int(context_seed("bad2", ctx), 6),
                "quote": f"{jokes[1]}，不算大问题但影响复购。",
                "suggestion": f"收集 20 条具体反馈，交给产品迭代排期。",
            },
        ],
        "insight_summary": (
            f"好评集中在「{_sps(product)[0]}」，负面声音主要是{jokes[0]}。"
            f"该商品评分 {rating}，评论样本 {len(samples)} 条，需在内容中主动管理预期。"
        ),
        "action_items": [
            f"详情页新增「{jokes[0]}」说明，减少信息差导致的差评",
            "把高赞好评做成 3 张用户证言卡片，用于私域与详情页",
            "对 3 星以下用户 48 小时内回访，争取二次体验",
        ],
    }


def mock_service_scripts(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    product = _p(ctx)
    user = _u(ctx)
    tags = _tags(user) or ["品质生活"]
    name = user.get("name_masked") or "你"
    sp = _sps(product)[0]
    price = float(product.get("price") or 0)
    lifecycle = _lifecycle(ctx)
    return {
        "scripts": [
            {
                "scenario": "首次咨询",
                "trigger": "用户询问是否适合自己",
                "content": f"你好，{name}。看到你关注{tags[0]}，这款{product.get('title')}的核心是「{sp}」，{PRICE_PHRASES[_price_band(ctx)][0]}。方便说下你最想解决的问题吗？我帮你判断合不合适，不合适也会直说。",
                "cta": "邀请用户补充使用场景",
            },
            {
                "scenario": "犹豫比价",
                "trigger": "用户说再看看/别家更便宜",
                "content": f"比价很正常。这款价格 {price:.0f} 元，贵出来的部分主要在「{sp}」和售后。你可以把正在对比的链接发我，我按同样口径帮你拆，不合适的我不会硬推。",
                "cta": "发送对比清单",
            },
            {
                "scenario": "催付未下单",
                "trigger": "加购 24 小时未支付",
                "content": f"{name}，你之前看的{product.get('title')}还在购物车。我不催你下单，只想提醒：这波库存和价保到本周末，如果还在犹豫，我可以先发你一份真实使用反馈。",
                "cta": "提供反馈合集而非直接催单",
            },
            {
                "scenario": "售后安抚",
                "trigger": "用户反馈体验不符预期",
                "content": "先跟你说声抱歉，让你有不好的体验。你方便拍一下具体情况吗？我先按售后规则给你处理，同时把问题反馈给产品。解决问题优先，不让流程消耗你。",
                "cta": "转人工售后并给出时限",
            },
            {
                "scenario": "复购唤醒",
                "trigger": "沉睡 45 天以上",
                "content": f"{name}，好久不见。看到你之前买过{product.get('title')}，用完了吗？这次不推销，给你留了一张{_profile(ctx)['benefits'][0]}的回归券，需要再领，不需要也不用回。",
                "cta": "发送一次性回归券",
            },
        ],
        "tone_guide": [
            f"语气保持{ctx.get('tone', '真诚')}，一次只推进一步",
            f"结合{lifecycle}阶段，先解决问题再谈转化",
            "不承诺绝对效果，不制造虚假稀缺",
        ],
        "forbidden_phrases": ["百分百有效", "最后一天（无依据）", "内部渠道私下转账", "保证比别家便宜"],
    }


def mock_compliance(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    prior = _prior(ctx)
    copies = find_copies(ctx)
    artifacts: dict[str, Any] = {}
    labels: dict[str, str] = {}
    if copies:
        for key, value in prior.items():
            if isinstance(value, dict) and isinstance(value.get("copies"), list):
                artifacts[key] = value
                labels[key] = ctx.get("step_labels", {}).get(key, key)
    else:
        for key, value in prior.items():
            if isinstance(value, dict):
                artifacts[key] = value
                labels[key] = ctx.get("step_labels", {}).get(key, key)
    if not artifacts:
        artifacts["marketing_copy"] = {"copies": copies}
        labels["marketing_copy"] = "营销文案"
    report = scan_artifacts(
        artifacts,
        absolute_words=ctx.get("absolute_words") or [],
        sensitive_words=ctx.get("compliance_words") or [],
        product=_p(ctx),
        step_labels=labels,
    )
    violations = report["violations"][:12]
    fixes = []
    for violation in violations:
        if violation["suggestion"] not in fixes:
            fixes.append(violation["suggestion"])
    return {
        "passed": report["passed"],
        "risk_level": report["risk_level"],
        "violations": violations,
        "price_consistency": {
            "passed": report["price_consistency"]["passed"],
            "detail": (
                f"检查 {report['price_consistency']['checked']} 处价格表述，"
                + ("未发现不一致。" if report["price_consistency"]["passed"] else f"发现 {len(report['price_consistency']['issues'])} 处问题。")
            ),
        },
        "summary": (
            f"扫描 {report['price_consistency']['checked']} 处价格表述与 {len(violations)} 个风险词，"
            f"风险等级{report['risk_level']}，合规分 {report['score']}。"
            + ("建议放行。" if report["passed"] else "建议修改后再上线。")
        ),
        "fixes": fixes[:6] or ["保持当前表述，发布前再次人工复核。"],
    }


def mock_quality_review(ctx: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    prior = _prior(ctx)
    seed = context_seed("quality", ctx)
    artifact_count = len([v for v in prior.values() if isinstance(v, dict)])
    copies = find_copies(ctx)
    sps = _sps(_p(ctx))
    coverage = overlap_ratio(sps[:3], json.dumps(prior, ensure_ascii=False))
    dimensions = [
        {"name": "目标一致性", "score": round(min(98, 72 + artifact_count * 3 + coverage * 12), 1), "comment": "产物覆盖了目标模板要求的主要环节。"},
        {"name": "营销表达", "score": round(74 + stable_int(seed + "copy", 18), 1), "comment": "标题与 CTA 完整，建议进一步压缩形容词。"},
        {"name": "个性化", "score": round(70 + coverage * 20, 1), "comment": "画像标签与卖点有引用，部分段落仍可更具体。"},
        {"name": "合规安全", "score": round(80 + stable_int(seed + "safe", 15), 1), "comment": "未发现高风险承诺，价格口径需保持统一。"},
        {"name": "可执行性", "score": round(76 + stable_int(seed + "exec", 14), 1), "comment": "动作与渠道清晰，可补充负责人和时间点。"},
    ]
    overall = round(sum(d["score"] for d in dimensions) / len(dimensions), 1)
    issues = []
    if not copies:
        issues.append({"severity": "高", "issue": "缺少营销文案产物", "suggestion": "先运行文案生成智能体"})
    if not any(isinstance(v, dict) and v.get("violations") is not None for v in prior.values()):
        issues.append({"severity": "中", "issue": "缺少合规审查记录", "suggestion": "在发布前补充合规智能体"})
    if coverage < 0.6:
        issues.append({"severity": "中", "issue": "核心卖点覆盖不足", "suggestion": "在标题或正文中至少覆盖 3 个核心卖点"})
    return {
        "verdict": "pass" if overall >= 78 and not issues else "revise",
        "overall": overall,
        "dimensions": dimensions,
        "issues": issues[:5] or [{"severity": "低", "issue": "无阻塞问题", "suggestion": "按常规审核流程发布"}],
        "highlights": [
            f"已生成 {len(copies)} 条文案，覆盖 {len(sps)} 个卖点",
            "步骤产物结构化，可直接进入人工终审",
        ],
    }


GENERATORS = {
    "user_portrait": mock_user_portrait,
    "selling_points": mock_selling_points,
    "audience_segments": mock_audience_segments,
    "recommendation": mock_recommendation,
    "marketing_copy": mock_marketing_copy,
    "promo_strategy": mock_promo_strategy,
    "campaign_plan": mock_campaign_plan,
    "review_insights": mock_review_insights,
    "service_scripts": mock_service_scripts,
    "compliance_check": mock_compliance,
    "quality_review": mock_quality_review,
}


def generic_generate(ctx: dict[str, Any], schema: dict[str, Any], *, key: str) -> dict[str, Any]:
    seed = context_seed(f"custom:{key}", ctx)
    hint = f"{_p(ctx).get('title', '商品')} / {_u(ctx).get('name_masked', '用户')} / {ctx.get('channel', '渠道')}"
    if not schema or (schema.get("type") == "object" and not schema.get("properties")):
        sps = _sps(_p(ctx))
        tags = _tags(_u(ctx)) or ["品质生活"]
        return {
            "summary": (
                f"针对{_u(ctx).get('name_masked', '目标用户')}的{_p(ctx).get('title', '商品')}，"
                f"在{ctx.get('channel', '当前渠道')}用{ctx.get('tone', '真诚')}语气完成「{key}」任务。"
            ),
            "key_points": [
                f"围绕「{sps[0]}」建立单一记忆点",
                f"结合标签「{tags[0]}」给出可验证证据",
                f"以{ctx.get('goal', {}).get('name', '当前目标')}为最终验收标准",
            ],
            "recommendation": f"先小范围测试 3 条素材，保留数据最好的一条再放量。",
            "confidence": round(0.7 + stable_int(seed, 25) / 100, 2),
        }
    value = generate_value(schema, seed=seed, name="result", hint=hint)
    if not isinstance(value, dict):
        value = {"result": value}
    return value


def generate_mock(purpose: str, ctx: dict[str, Any], schema: dict[str, Any], *, key: str = "") -> dict[str, Any]:
    generator = GENERATORS.get(purpose)
    if generator:
        return generator(ctx, schema)
    return generic_generate(ctx, schema, key=key or purpose)
