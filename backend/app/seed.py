"""Seed data: 30 Chinese user profiles, 20 products, 11 agents, 7 goals."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from .agents.builtin import BUILTIN_AGENTS
from .models import (
    AgentDefinition,
    AgentVersion,
    AppSetting,
    GoalTemplate,
    Product,
    RunEvent,
    StepRun,
    TaskRun,
    UserProfile,
    now_ms,
)
from .settings_store import SETTINGS_KEY, default_settings

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
USER_SEED: list[dict[str, Any]] = [
    {"id": "u001", "name": "林晚晴", "gender": "女", "age": 28, "city": "上海", "city_tier": "一线", "lifecycle": "高价值", "cats": ["美妆护肤", "咖啡饮品"], "band": "中高", "activity": 92, "orders": 18, "spend": 12860, "aov": 714, "last": 2, "tags": ["成分党", "熬夜党", "通勤白领"], "job": "品牌策划", "income": "25-35K", "edu": "本科", "marital": "未婚"},
    {"id": "u002", "name": "陈嘉树", "gender": "男", "age": 32, "city": "北京", "city_tier": "一线", "lifecycle": "活跃", "cats": ["数码配件", "运动户外"], "band": "高", "activity": 81, "orders": 12, "spend": 9680, "aov": 806, "last": 5, "tags": ["数码控", "效率工具", "夜跑"], "job": "产品经理", "income": "30-45K", "edu": "硕士", "marital": "已婚"},
    {"id": "u003", "name": "苏念", "gender": "女", "age": 26, "city": "杭州", "city_tier": "新一线", "lifecycle": "新客", "cats": ["美妆护肤"], "band": "中", "activity": 67, "orders": 2, "spend": 486, "aov": 243, "last": 3, "tags": ["敏感肌", "学生党", "成分党"], "job": "新媒体运营", "income": "10-15K", "edu": "本科", "marital": "未婚"},
    {"id": "u004", "name": "周远", "gender": "男", "age": 35, "city": "成都", "city_tier": "新一线", "lifecycle": "沉睡", "cats": ["家居生活", "食品健康"], "band": "中", "activity": 38, "orders": 6, "spend": 2460, "aov": 410, "last": 68, "tags": ["居家派", "性价比", "轻食"], "job": "中学教师", "income": "12-18K", "edu": "硕士", "marital": "已婚", "consent": False},
    {"id": "u005", "name": "顾星然", "gender": "女", "age": 24, "city": "广州", "city_tier": "一线", "lifecycle": "活跃", "cats": ["咖啡饮品", "食品健康"], "band": "低", "activity": 74, "orders": 9, "spend": 892, "aov": 99, "last": 4, "tags": ["咖啡续命", "控糖", "性价比"], "job": "插画师", "income": "8-12K", "edu": "本科", "marital": "未婚"},
    {"id": "u006", "name": "沈听澜", "gender": "女", "age": 31, "city": "深圳", "city_tier": "一线", "lifecycle": "高价值", "cats": ["美妆护肤", "家居生活"], "band": "高", "activity": 88, "orders": 21, "spend": 18600, "aov": 886, "last": 1, "tags": ["精致生活", "抗初老", "送礼"], "job": "投资经理", "income": "40-60K", "edu": "硕士", "marital": "已婚"},
    {"id": "u007", "name": "许承宇", "gender": "男", "age": 29, "city": "武汉", "city_tier": "新一线", "lifecycle": "潜客", "cats": ["运动户外"], "band": "中", "activity": 45, "orders": 0, "spend": 0, "aov": 0, "last": 12, "tags": ["健身新手", "装备党", "对比测评"], "job": "工程师", "income": "15-22K", "edu": "本科", "marital": "未婚"},
    {"id": "u008", "name": "唐可", "gender": "女", "age": 27, "city": "南京", "city_tier": "新一线", "lifecycle": "活跃", "cats": ["家居生活"], "band": "中", "activity": 76, "orders": 7, "spend": 2190, "aov": 313, "last": 6, "tags": ["租房改造", "收纳", "氛围感"], "job": "UI 设计师", "income": "18-25K", "edu": "本科", "marital": "未婚"},
    {"id": "u009", "name": "江砚", "gender": "男", "age": 36, "city": "苏州", "city_tier": "二线", "lifecycle": "流失", "cats": ["数码配件"], "band": "中高", "activity": 21, "orders": 4, "spend": 1860, "aov": 465, "last": 122, "tags": ["极简", "商务", "效率工具"], "job": "外贸经理", "income": "20-30K", "edu": "本科", "marital": "已婚"},
    {"id": "u010", "name": "温言", "gender": "女", "age": 33, "city": "重庆", "city_tier": "新一线", "lifecycle": "沉睡", "cats": ["食品健康", "美妆护肤"], "band": "低", "activity": 41, "orders": 5, "spend": 780, "aov": 156, "last": 54, "tags": ["宝妈", "控糖", "性价比"], "job": "会计", "income": "8-12K", "edu": "本科", "marital": "已婚"},
    {"id": "u011", "name": "陆一鸣", "gender": "男", "age": 25, "city": "西安", "city_tier": "二线", "lifecycle": "新客", "cats": ["运动户外", "数码配件"], "band": "低", "activity": 58, "orders": 1, "spend": 249, "aov": 249, "last": 8, "tags": ["徒步", "学生党", "数码控"], "job": "研究生", "income": "3-5K", "edu": "硕士在读", "marital": "未婚"},
    {"id": "u012", "name": "白露", "gender": "女", "age": 30, "city": "长沙", "city_tier": "新一线", "lifecycle": "活跃", "cats": ["咖啡饮品"], "band": "中", "activity": 69, "orders": 8, "spend": 1240, "aov": 155, "last": 3, "tags": ["咖啡续命", "手冲", "小众品牌"], "job": "编辑", "income": "10-15K", "edu": "本科", "marital": "未婚"},
    {"id": "u013", "name": "程屿", "gender": "男", "age": 34, "city": "青岛", "city_tier": "二线", "lifecycle": "高价值", "cats": ["家居生活"], "band": "高", "activity": 84, "orders": 14, "spend": 11200, "aov": 800, "last": 7, "tags": ["品质家居", "原木风", "长期主义"], "job": "建筑设计师", "income": "25-35K", "edu": "硕士", "marital": "已婚"},
    {"id": "u014", "name": "苏清和", "gender": "女", "age": 39, "city": "上海", "city_tier": "一线", "lifecycle": "沉睡", "cats": ["美妆护肤"], "band": "高", "activity": 36, "orders": 9, "spend": 6480, "aov": 720, "last": 75, "tags": ["抗老", "高端护肤", "医美"], "job": "律所合伙人", "income": "60K+", "edu": "硕士", "marital": "已婚"},
    {"id": "u015", "name": "韩以安", "gender": "女", "age": 23, "city": "郑州", "city_tier": "二线", "lifecycle": "潜客", "cats": ["美妆护肤", "食品健康"], "band": "低", "activity": 52, "orders": 0, "spend": 0, "aov": 0, "last": 15, "tags": ["学生党", "平价彩妆", "控糖"], "job": "应届生", "income": "3-5K", "edu": "本科", "marital": "未婚"},
    {"id": "u016", "name": "赵岚", "gender": "女", "age": 41, "city": "北京", "city_tier": "一线", "lifecycle": "活跃", "cats": ["食品健康", "家居生活"], "band": "中高", "activity": 71, "orders": 11, "spend": 5620, "aov": 511, "last": 9, "tags": ["家庭采购", "健康饮食", "品质生活"], "job": "医生", "income": "25-35K", "edu": "博士", "marital": "已婚"},
    {"id": "u017", "name": "何川", "gender": "男", "age": 28, "city": "成都", "city_tier": "新一线", "lifecycle": "流失", "cats": ["咖啡饮品"], "band": "中", "activity": 19, "orders": 3, "spend": 420, "aov": 140, "last": 158, "tags": ["咖啡续命", "宅家", "夜猫子"], "job": "程序员", "income": "18-25K", "edu": "本科", "marital": "未婚"},
    {"id": "u018", "name": "余笙", "gender": "女", "age": 26, "city": "杭州", "city_tier": "新一线", "lifecycle": "新客", "cats": ["家居生活"], "band": "中", "activity": 63, "orders": 1, "spend": 269, "aov": 269, "last": 4, "tags": ["氛围感", "香薰", "独居"], "job": "电商运营", "income": "12-18K", "edu": "本科", "marital": "未婚"},
    {"id": "u019", "name": "高聿", "gender": "男", "age": 37, "city": "深圳", "city_tier": "一线", "lifecycle": "活跃", "cats": ["数码配件"], "band": "高", "activity": 79, "orders": 13, "spend": 8960, "aov": 689, "last": 5, "tags": ["数码控", "桌面美学", "效率工具"], "job": "创业者", "income": "40K+", "edu": "硕士", "marital": "已婚"},
    {"id": "u020", "name": "梁月", "gender": "女", "age": 29, "city": "广州", "city_tier": "一线", "lifecycle": "沉睡", "cats": ["美妆护肤"], "band": "中高", "activity": 34, "orders": 6, "spend": 3120, "aov": 520, "last": 92, "tags": ["敏感肌", "成分党", "轻医美"], "job": "广告策划", "income": "20-30K", "edu": "本科", "marital": "未婚", "consent": False},
    {"id": "u021", "name": "罗一诺", "gender": "女", "age": 22, "city": "合肥", "city_tier": "二线", "lifecycle": "新客", "cats": ["食品健康"], "band": "低", "activity": 61, "orders": 2, "spend": 138, "aov": 69, "last": 2, "tags": ["学生党", "宿舍好物", "零食"], "job": "本科生", "income": "2-3K", "edu": "本科在读", "marital": "未婚"},
    {"id": "u022", "name": "谢云舟", "gender": "男", "age": 33, "city": "南京", "city_tier": "新一线", "lifecycle": "高价值", "cats": ["运动户外", "咖啡饮品"], "band": "中高", "activity": 86, "orders": 16, "spend": 10540, "aov": 659, "last": 3, "tags": ["越野跑", "露营", "咖啡续命"], "job": "医药销售", "income": "25-35K", "edu": "本科", "marital": "已婚"},
    {"id": "u023", "name": "邵雨", "gender": "女", "age": 31, "city": "武汉", "city_tier": "新一线", "lifecycle": "活跃", "cats": ["家居生活", "美妆护肤"], "band": "中", "activity": 73, "orders": 10, "spend": 3480, "aov": 348, "last": 6, "tags": ["收纳", "通勤", "品质生活"], "job": "人力资源", "income": "15-20K", "edu": "本科", "marital": "已婚"},
    {"id": "u024", "name": "秦朗", "gender": "男", "age": 45, "city": "天津", "city_tier": "二线", "lifecycle": "高价值", "cats": ["食品健康"], "band": "高", "activity": 82, "orders": 17, "spend": 9860, "aov": 580, "last": 8, "tags": ["健康饮食", "礼赠", "长期主义"], "job": "企业高管", "income": "50K+", "edu": "硕士", "marital": "已婚"},
    {"id": "u025", "name": "叶知秋", "gender": "女", "age": 27, "city": "苏州", "city_tier": "二线", "lifecycle": "潜客", "cats": ["咖啡饮品", "家居生活"], "band": "中", "activity": 49, "orders": 0, "spend": 0, "aov": 0, "last": 11, "tags": ["手冲", "独居", "氛围感"], "job": "翻译", "income": "10-15K", "edu": "硕士", "marital": "未婚"},
    {"id": "u026", "name": "孟可", "gender": "女", "age": 24, "city": "成都", "city_tier": "新一线", "lifecycle": "活跃", "cats": ["美妆护肤"], "band": "低", "activity": 72, "orders": 8, "spend": 920, "aov": 115, "last": 2, "tags": ["平价彩妆", "学生党", "油皮"], "job": "咖啡师", "income": "5-8K", "edu": "大专", "marital": "未婚"},
    {"id": "u027", "name": "裴然", "gender": "男", "age": 30, "city": "上海", "city_tier": "一线", "lifecycle": "流失", "cats": ["数码配件", "运动户外"], "band": "高", "activity": 25, "orders": 5, "spend": 4260, "aov": 852, "last": 134, "tags": ["数码控", "健身", "高客单"], "job": "金融分析", "income": "35-50K", "edu": "硕士", "marital": "未婚"},
    {"id": "u028", "name": "蒋南", "gender": "女", "age": 35, "city": "深圳", "city_tier": "一线", "lifecycle": "活跃", "cats": ["家居生活"], "band": "中高", "activity": 77, "orders": 12, "spend": 6820, "aov": 568, "last": 4, "tags": ["品质家居", "亲子", "收纳"], "job": "律师", "income": "30-40K", "edu": "硕士", "marital": "已婚"},
    {"id": "u029", "name": "夏栀", "gender": "女", "age": 29, "city": "杭州", "city_tier": "新一线", "lifecycle": "沉睡", "cats": ["咖啡饮品", "美妆护肤"], "band": "中", "activity": 39, "orders": 4, "spend": 1120, "aov": 280, "last": 61, "tags": ["咖啡续命", "敏感肌", "通勤"], "job": "内容编辑", "income": "12-18K", "edu": "本科", "marital": "未婚"},
    {"id": "u030", "name": "傅行", "gender": "男", "age": 38, "city": "北京", "city_tier": "一线", "lifecycle": "高价值", "cats": ["数码配件", "家居生活"], "band": "高", "activity": 90, "orders": 22, "spend": 21400, "aov": 973, "last": 1, "tags": ["数码控", "原木风", "效率工具"], "job": "技术总监", "income": "60K+", "edu": "硕士", "marital": "已婚"},
]

CITY_DISTRICT = {
    "上海": "徐汇区", "北京": "朝阳区", "杭州": "西湖区", "成都": "武侯区", "广州": "天河区",
    "深圳": "南山区", "武汉": "洪山区", "南京": "鼓楼区", "苏州": "工业园区", "重庆": "渝北区",
    "西安": "雁塔区", "长沙": "岳麓区", "青岛": "市南区", "郑州": "金水区", "合肥": "蜀山区",
    "天津": "和平区",
}

BEHAVIOR_NOTES = {
    "高价值": "高频复购，客单价稳定，对专属权益与新品首发敏感，适合会员深度运营。",
    "活跃": "近 30 天有浏览/加购行为，内容互动稳定，适合场景化种草与组合推荐。",
    "新客": "首单完成不久，处于体验验证期，需要使用引导与第二单激励。",
    "沉睡": "连续 45 天以上无购买，仍保留内容打开行为，适合低门槛唤醒。",
    "流失": "超过 90 天未活跃，历史客单较高但信任下降，需要服务修复而非硬推。",
    "潜客": "尚未下单，处于信息收集与比价阶段，适合测评、对比与低风险试用。",
}

REVIEW_TEXTS = {
    "美妆护肤": ["用了一个月，肤感比以前稳定，早上不再急着遮瑕。", "质地轻薄，混油皮夏天也能接受，会回购。", "味道有点重，效果还行，希望包装再简洁些。"],
    "咖啡饮品": ["冷萃很干净，下午开会前来一条刚好。", "挂耳香气不错，滤纸稍微薄了一点。", "价格合适，办公室囤货首选。"],
    "家居生活": ["质感比图片好，放在客厅很协调。", "安装说明可以再清楚一点，整体满意。", "香薰味道高级，不刺鼻，会送朋友。"],
    "运动户外": ["跑了一周，缓震比旧鞋好，尺码偏小半码。", "轻量好收纳，露营带着很方便。", "初穿有点硬，磨合几天后舒服很多。"],
    "数码配件": ["磁吸很稳，出差带着省心。", "充电速度符合预期，指示灯夜里有点亮。", "桌面瞬间清爽，接口够用。"],
    "食品健康": ["配料表干净，下午饿的时候来一包刚好。", "口感偏淡，但控糖的人能接受。", "独立包装方便，回购第三次了。"],
}


def _mask_name(name: str) -> str:
    return name[0] + "**" if name else "匿名用户"


def _phone(index: int) -> str:
    return f"1{3 + index % 5}{index % 10}****{1000 + index * 37 % 9000}"


def _email(name: str, index: int) -> str:
    return f"{'abcdefghij'[index % 10]}***{index:02d}@example.com"


def build_user(seed: dict[str, Any], index: int) -> UserProfile:
    product_ids = [f"p{1 + (index + offset) % 20:03d}" for offset in range(3)]
    orders = []
    for order_index in range(min(2, max(1, seed["orders"] // 4))):
        amount = round(seed["aov"] * (1 + 0.1 * order_index), 2) if seed["aov"] else 0
        orders.append(
            {
                "order_id": f"SO2026{index:02d}{order_index + 1}",
                "date": (date(2026, 3, 1) - timedelta(days=index * 7 + order_index * 23)).isoformat(),
                "channel": ["天猫", "京东", "抖音商城", "微信小程序"][(index + order_index) % 4],
                "items": [{"product_id": product_ids[order_index], "qty": 1, "amount": amount}],
                "amount": amount,
                "status": "已完成",
            }
        )
    reviews = []
    for review_index in range(2):
        category = seed["cats"][review_index % len(seed["cats"])]
        text = REVIEW_TEXTS[category][(index + review_index) % 3]
        reviews.append(
            {
                "review_id": f"RV{index:02d}{review_index + 1}",
                "product_id": product_ids[review_index],
                "rating": [5, 4, 5, 3][(index + review_index) % 4],
                "text": text,
                "date": (date(2026, 2, 10) - timedelta(days=index * 3 + review_index * 11)).isoformat(),
            }
        )
    return UserProfile(
        id=seed["id"],
        name=seed["name"],
        name_masked=_mask_name(seed["name"]),
        gender=seed["gender"],
        age=seed["age"],
        city=f"{seed['city']}·{CITY_DISTRICT.get(seed['city'], '')}",
        city_tier=seed["city_tier"],
        lifecycle_stage=seed["lifecycle"],
        preferred_categories=seed["cats"],
        price_band=seed["band"],
        activity_score=seed["activity"],
        orders_count=seed["orders"],
        total_spend=float(seed["spend"]),
        avg_order_value=float(seed["aov"]),
        last_active_days=seed["last"],
        tags=seed["tags"],
        demographics={
            "occupation": seed["job"],
            "income": seed["income"],
            "education": seed["edu"],
            "marital_status": seed["marital"],
            "city_tier": seed["city_tier"],
        },
        behavior_summary=(
            f"{seed['city']}{seed['city_tier']}用户，偏好{'、'.join(seed['cats'])}，价格带{seed['band']}。"
            + BEHAVIOR_NOTES.get(seed["lifecycle"], "")
            + f" 最近 {seed['last']} 天内有内容互动。"
        ),
        orders=orders,
        reviews=reviews,
        phone_masked=_phone(index),
        email_masked=_email(seed["name"], index),
        consent_marketing=seed.get("consent", True),
    )


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
PRODUCT_SEED: list[dict[str, Any]] = [
    {"id": "p001", "title": "微囊咖啡因精华液", "brand": "澄野", "category": "美妆护肤", "sub": "面部精华", "price": 269, "original": 329, "cost": 96, "stock": 320, "rating": 4.8, "reviews": 1286, "sps": ["微囊包裹咖啡因", "5%烟酰胺复配", "28天稳定肤感", "无酒精香精"], "attrs": {"规格": "30ml", "适用肤质": "混油/暗沉", "核心成分": "咖啡因+烟酰胺", "保质期": "3年"}, "audience": ["成分党", "熬夜党", "通勤白领"], "summary": "好评集中在提亮与肤感稳定，差评主要提到香味偏重与泵头难按压。", "accent": "#C2410C"},
    {"id": "p002", "title": "云顶冷萃咖啡液 8 条装", "brand": "山昼", "category": "咖啡饮品", "sub": "冷萃液", "price": 89, "original": 119, "cost": 32, "stock": 860, "rating": 4.9, "reviews": 3240, "sps": ["12 小时低温冷萃", "0 糖 0 脂", "阿拉比卡豆", "独立锁鲜条装"], "attrs": {"规格": "25ml×8", "烘焙度": "中浅烘", "保质期": "9个月", "冲泡": "加水/奶即饮"}, "audience": ["咖啡续命", "控糖", "通勤白领"], "summary": "用户称赞干净顺口、携带方便；部分用户希望苦味再柔和一点。", "accent": "#92400E"},
    {"id": "p003", "title": "森屿香薰蜡烛礼盒", "brand": "森屿", "category": "家居生活", "sub": "香薰", "price": 198, "original": 268, "cost": 70, "stock": 240, "rating": 4.8, "reviews": 862, "sps": ["天然大豆蜡", "雪松与无花果调", "45 小时燃烧时长", "可复用陶瓷杯"], "attrs": {"规格": "220g×1", "香调": "木质调", "燃烧时长": "45h", "礼盒": "含贺卡"}, "audience": ["氛围感", "独居", "送礼"], "summary": "香味高级不刺鼻，适合送礼；有用户反馈包装易留指纹、燃烧初期香味偏淡。", "accent": "#4D7C0F"},
    {"id": "p004", "title": "逐风轻量跑鞋", "brand": "逐风", "category": "运动户外", "sub": "跑鞋", "price": 459, "original": 599, "cost": 180, "stock": 410, "rating": 4.7, "reviews": 2140, "sps": ["单只 218g 轻量", "全掌缓震中底", "透气飞织鞋面", "夜跑反光条"], "attrs": {"重量": "218g", "落差": "8mm", "适用": "5-10km 日常跑", "鞋面": "飞织"}, "audience": ["夜跑", "健身新手", "徒步"], "summary": "轻量与缓震表现好，尺码偏小是被提及最多的问题。", "accent": "#0F766E"},
    {"id": "p005", "title": "星环磁吸充电宝", "brand": "星环", "category": "数码配件", "sub": "移动电源", "price": 229, "original": 299, "cost": 88, "stock": 520, "rating": 4.8, "reviews": 1760, "sps": ["10000mAh 容量", "磁吸即充", "20W 双向快充", "航空铝外壳"], "attrs": {"容量": "10000mAh", "功率": "20W", "重量": "198g", "接口": "USB-C"}, "audience": ["数码控", "出差", "效率工具"], "summary": "磁吸稳固、出差方便；指示灯偏亮和充电略发热是主要槽点。", "accent": "#1D4ED8"},
    {"id": "p006", "title": "低 GI 燕麦脆", "brand": "原野", "category": "食品健康", "sub": "谷物零食", "price": 59, "original": 79, "cost": 21, "stock": 1200, "rating": 4.7, "reviews": 2890, "sps": ["低 GI 认证", "0 添加蔗糖", "每份 6g 膳食纤维", "独立小包装"], "attrs": {"规格": "30g×12", "GI值": "≤55", "保质期": "12个月", "口味": "可可/原味"}, "audience": ["控糖", "轻食", "学生党"], "summary": "配料表干净、控糖友好；口感偏淡和包装偏小被多次提到。", "accent": "#B45309"},
    {"id": "p007", "title": "澄野氨基酸洁面慕斯", "brand": "澄野", "category": "美妆护肤", "sub": "洁面", "price": 129, "original": 159, "cost": 42, "stock": 680, "rating": 4.8, "reviews": 1950, "sps": ["氨基酸表活", "pH 5.5 弱酸性", "一按出泡", "敏感肌适用"], "attrs": {"规格": "150ml", "pH": "5.5", "适用肤质": "敏感肌/干皮", "泡沫": "绵密"}, "audience": ["敏感肌", "学生党", "成分党"], "summary": "温和不紧绷，敏感肌友好；泵头偶尔难按压。", "accent": "#BE185D"},
    {"id": "p008", "title": "山昼挂耳咖啡礼盒", "brand": "山昼", "category": "咖啡饮品", "sub": "挂耳咖啡", "price": 168, "original": 228, "cost": 60, "stock": 360, "rating": 4.9, "reviews": 1430, "sps": ["单一产区豆", "烘焙日期新鲜", "10 包装礼盒", "手冲级滤纸"], "attrs": {"规格": "10g×10", "产区": "埃塞俄比亚", "烘焙度": "浅烘", "礼盒": "含风味卡"}, "audience": ["手冲", "咖啡续命", "送礼"], "summary": "花香明显、送礼体面；滤纸偏薄易破被多次提及。", "accent": "#7C2D12"},
    {"id": "p009", "title": "云眠亚麻四件套", "brand": "云眠", "category": "家居生活", "sub": "床品", "price": 699, "original": 899, "cost": 260, "stock": 180, "rating": 4.7, "reviews": 760, "sps": ["100% 亚麻", "透气吸湿", "预缩水处理", "四季可用"], "attrs": {"材质": "亚麻", "规格": "1.8m床", "克重": "165g/㎡", "颜色": "燕麦/雾蓝"}, "audience": ["品质家居", "原木风", "长期主义"], "summary": "质感与透气性好，初洗略有浮毛，颜色存在轻微色差。", "accent": "#78716C"},
    {"id": "p010", "title": "逐风三合一冲锋衣", "brand": "逐风", "category": "运动户外", "sub": "冲锋衣", "price": 899, "original": 1099, "cost": 350, "stock": 150, "rating": 4.8, "reviews": 980, "sps": ["防水指数 15000mm", "三层压胶", "可拆卸抓绒内胆", "腋下透气拉链"], "attrs": {"防水": "15000mm", "透气": "8000g", "内胆": "抓绒可拆", "适用": "徒步/通勤"}, "audience": ["徒步", "露营", "高客单"], "summary": "防风防水可靠，内胆保暖；部分用户觉得版型偏大。", "accent": "#166534"},
    {"id": "p011", "title": "星环氮化镓充电器 65W", "brand": "星环", "category": "数码配件", "sub": "充电器", "price": 159, "original": 199, "cost": 58, "stock": 750, "rating": 4.8, "reviews": 2230, "sps": ["65W 三口输出", "氮化镓小体积", "折叠插脚", "温控保护"], "attrs": {"功率": "65W", "接口": "2C1A", "体积": "52mm³", "重量": "112g"}, "audience": ["数码控", "出差", "桌面美学"], "summary": "体积小、三口够用；高负载时略有发热但可接受。", "accent": "#1E3A8A"},
    {"id": "p012", "title": "原野冻干莓果混合装", "brand": "原野", "category": "食品健康", "sub": "果蔬零食", "price": 79, "original": 99, "cost": 28, "stock": 940, "rating": 4.6, "reviews": 1520, "sps": ["冻干锁鲜", "0 添加糖", "三种莓果混合", "独立小袋"], "attrs": {"规格": "20g×10", "工艺": "冻干", "保质期": "10个月", "产地": "云南"}, "audience": ["健康饮食", "控糖", "宝妈"], "summary": "酸甜适口、配料干净；有用户反馈碎果比例偏高。", "accent": "#9F1239"},
    {"id": "p013", "title": "澄野视黄醇晚霜", "brand": "澄野", "category": "美妆护肤", "sub": "面霜", "price": 399, "original": 459, "cost": 140, "stock": 260, "rating": 4.7, "reviews": 870, "sps": ["0.3% 包裹视黄醇", "神经酰胺修护", "夜间缓释", "无香精"], "attrs": {"规格": "50g", "核心成分": "视黄醇+神经酰胺", "适用": "初老/干皮", "使用": "夜间"}, "audience": ["抗初老", "抗老", "成分党"], "summary": "细纹改善被多次提及，需建立耐受；少数用户反馈初期有刺痛。", "accent": "#9D174D"},
    {"id": "p014", "title": "山昼气泡冷萃", "brand": "山昼", "category": "咖啡饮品", "sub": "气泡咖啡", "price": 69, "original": 89, "cost": 24, "stock": 620, "rating": 4.7, "reviews": 1130, "sps": ["气泡感清爽", "0 糖 0 脂", "低咖啡因", "即开即饮"], "attrs": {"规格": "330ml×6", "咖啡因": "低因", "保质期": "12个月", "温度": "冰镇更佳"}, "audience": ["咖啡续命", "控糖", "尝鲜"], "summary": "夏天解腻、气泡感足；部分用户觉得咖啡味偏淡。", "accent": "#0C4A6E"},
    {"id": "p015", "title": "云眠分区护颈枕", "brand": "云眠", "category": "家居生活", "sub": "枕头", "price": 269, "original": 329, "cost": 95, "stock": 430, "rating": 4.8, "reviews": 1380, "sps": ["分区承托", "记忆棉慢回弹", "可拆洗枕套", "高低两用"], "attrs": {"材质": "记忆棉", "高度": "9/11cm", "适用": "侧睡/仰睡", "枕套": "可拆洗"}, "audience": ["品质家居", "睡眠", "颈椎不适"], "summary": "支撑感明显、睡醒不落枕；初用有轻微气味。", "accent": "#0369A1"},
    {"id": "p016", "title": "逐风折叠露营椅", "brand": "逐风", "category": "运动户外", "sub": "露营椅", "price": 249, "original": 299, "cost": 86, "stock": 300, "rating": 4.7, "reviews": 640, "sps": ["铝合金轻量框架", "承重 120kg", "一秒折叠", "带收纳袋"], "attrs": {"重量": "1.9kg", "承重": "120kg", "折叠": "一秒", "面料": "600D 牛津布"}, "audience": ["露营", "徒步", "家庭出行"], "summary": "轻便好收纳、承重稳；收纳袋偏薄是主要反馈。", "accent": "#3F6212"},
    {"id": "p017", "title": "星环桌面拓展坞 8 合 1", "brand": "星环", "category": "数码配件", "sub": "拓展坞", "price": 329, "original": 399, "cost": 120, "stock": 380, "rating": 4.8, "reviews": 920, "sps": ["8 合 1 接口", "4K 60Hz 输出", "千兆网口", "全铝散热"], "attrs": {"接口": "8合1", "视频": "4K60Hz", "网口": "千兆", "供电": "PD100W"}, "audience": ["桌面美学", "效率工具", "数码控"], "summary": "接口齐全、桌面整洁；个别用户反馈高负载时温热。", "accent": "#312E81"},
    {"id": "p018", "title": "原野高蛋白鸡肉脆", "brand": "原野", "category": "食品健康", "sub": "肉干零食", "price": 49, "original": 69, "cost": 17, "stock": 1500, "rating": 4.6, "reviews": 2010, "sps": ["每份 20g 蛋白", "非油炸", "0 添加蔗糖", "独立包装"], "attrs": {"规格": "25g×8", "蛋白": "20g/份", "工艺": "低温烘烤", "口味": "黑椒/原味"}, "audience": ["健身", "控糖", "学生党"], "summary": "高蛋白解馋、口感偏硬；调味偏咸被多次提到。", "accent": "#7F1D1D"},
    {"id": "p019", "title": "澄野轻透防晒乳 SPF50+", "brand": "澄野", "category": "美妆护肤", "sub": "防晒", "price": 189, "original": 229, "cost": 62, "stock": 560, "rating": 4.7, "reviews": 1670, "sps": ["SPF50+ PA++++", "轻透不搓泥", "无酒精", "可上妆"], "attrs": {"规格": "50ml", "防晒": "SPF50+", "质地": "轻透", "适用": "通勤/户外"}, "audience": ["通勤白领", "敏感肌", "油皮"], "summary": "不搓泥、通勤足够；部分用户反馈需要补涂。", "accent": "#A16207"},
    {"id": "p020", "title": "山昼手冲咖啡套装", "brand": "山昼", "category": "咖啡饮品", "sub": "咖啡器具", "price": 299, "original": 369, "cost": 108, "stock": 210, "rating": 4.8, "reviews": 530, "sps": ["手冲壶+滤杯组合", "304 不锈钢", "细口控流", "含 20 张滤纸"], "attrs": {"材质": "304不锈钢", "容量": "600ml", "包含": "壶/滤杯/滤纸", "适用": "入门手冲"}, "audience": ["手冲", "咖啡续命", "送礼"], "summary": "入门友好、控流稳定；壶身略重，滤纸消耗需补购。", "accent": "#78350F"},
]

PRODUCT_REVIEWS = {
    "p001": [{"rating": 5, "text": "连续用了三周，早上肤色没那么暗，质地也不黏。", "date": "2026-04-02", "user": "匿***"}, {"rating": 4, "text": "效果可以，就是香味对我来说有点重。", "date": "2026-03-18", "user": "小***"}, {"rating": 3, "text": "泵头不太好按，内容物还行。", "date": "2026-03-02", "user": "林***"}],
    "p002": [{"rating": 5, "text": "冷水一冲就好，办公室囤了一箱。", "date": "2026-04-05", "user": "陈***"}, {"rating": 5, "text": "不酸不苦，配牛奶很好喝。", "date": "2026-03-28", "user": "顾***"}, {"rating": 4, "text": "很方便，希望苦味再明显一点。", "date": "2026-03-11", "user": "白***"}],
    "p003": [{"rating": 5, "text": "雪松味很干净，放卧室刚刚好。", "date": "2026-03-22", "user": "余***"}, {"rating": 4, "text": "送人很体面，杯子可以复用这点加分。", "date": "2026-03-09", "user": "邵***"}],
    "p004": [{"rating": 5, "text": "夜跑反光条很实用，缓震比旧鞋好。", "date": "2026-04-01", "user": "谢***"}, {"rating": 4, "text": "轻是真的轻，建议买大半码。", "date": "2026-03-15", "user": "陆***"}],
    "p005": [{"rating": 5, "text": "出差带上飞机没问题，磁吸很稳。", "date": "2026-03-30", "user": "高***"}, {"rating": 4, "text": "充电时会温热，指示灯晚上有点亮。", "date": "2026-03-12", "user": "裴***"}],
    "p006": [{"rating": 5, "text": "控糖期当下午茶，饱腹感不错。", "date": "2026-04-03", "user": "赵***"}, {"rating": 4, "text": "味道偏淡，配酸奶刚好。", "date": "2026-03-19", "user": "罗***"}],
    "p007": [{"rating": 5, "text": "敏感肌用着不紧绷，泡沫细。", "date": "2026-03-25", "user": "苏***"}, {"rating": 4, "text": "温和，泵头偶尔要按两次。", "date": "2026-03-06", "user": "孟***"}],
    "p008": [{"rating": 5, "text": "花香很明显，送礼很有面子。", "date": "2026-04-04", "user": "叶***"}, {"rating": 4, "text": "滤纸有点薄，注水要慢。", "date": "2026-03-16", "user": "何***"}],
    "p009": [{"rating": 5, "text": "亚麻质感很好，越洗越软。", "date": "2026-03-27", "user": "蒋***"}, {"rating": 4, "text": "第一次洗有浮毛，颜色比图片浅一点。", "date": "2026-03-03", "user": "程***"}],
    "p010": [{"rating": 5, "text": "山里下雨扛住了，内胆也暖和。", "date": "2026-04-06", "user": "谢***"}, {"rating": 4, "text": "版型偏大，建议按尺码表选小一码。", "date": "2026-03-20", "user": "许***"}],
    "p011": [{"rating": 5, "text": "一个头带电脑手机，出差省事。", "date": "2026-04-02", "user": "陈***"}, {"rating": 4, "text": "满载会热，但没到烫手。", "date": "2026-03-13", "user": "傅***"}],
    "p012": [{"rating": 4, "text": "酸甜适中，碎果比想象中多。", "date": "2026-03-24", "user": "温***"}, {"rating": 5, "text": "配料干净，孩子也爱吃。", "date": "2026-03-08", "user": "赵***"}],
    "p013": [{"rating": 5, "text": "建立耐受后细纹有变淡，晚上用很舒服。", "date": "2026-04-01", "user": "沈***"}, {"rating": 3, "text": "第一周有点刺痛，敏感肌要谨慎。", "date": "2026-03-14", "user": "梁***"}],
    "p014": [{"rating": 4, "text": "冰镇后很爽，咖啡味偏淡。", "date": "2026-03-26", "user": "白***"}, {"rating": 5, "text": "夏天替代汽水，0 糖没负担。", "date": "2026-03-10", "user": "顾***"}],
    "p015": [{"rating": 5, "text": "侧睡不压肩，早上脖子轻松很多。", "date": "2026-03-29", "user": "邵***"}, {"rating": 4, "text": "刚拆有味道，晾两天就好了。", "date": "2026-03-07", "user": "周***"}],
    "p016": [{"rating": 5, "text": "收纳后很小，承重没问题。", "date": "2026-04-03", "user": "陆***"}, {"rating": 4, "text": "椅子不错，收纳袋可以再厚一点。", "date": "2026-03-17", "user": "许***"}],
    "p017": [{"rating": 5, "text": "一线连显示器网线，桌面清爽。", "date": "2026-03-31", "user": "傅***"}, {"rating": 4, "text": "接口够用，满载有点温。", "date": "2026-03-05", "user": "江***"}],
    "p018": [{"rating": 4, "text": "蛋白含量高，口感偏硬但耐嚼。", "date": "2026-03-23", "user": "罗***"}, {"rating": 5, "text": "健身后来一包，比蛋白棒便宜。", "date": "2026-03-04", "user": "陈***"}],
    "p019": [{"rating": 5, "text": "不搓泥，通勤够用，后续上妆也服帖。", "date": "2026-03-28", "user": "林***"}, {"rating": 4, "text": "户外要记得补涂，质地是舒服的。", "date": "2026-03-09", "user": "苏***"}],
    "p020": [{"rating": 5, "text": "入门手冲够用了，控流很稳。", "date": "2026-04-02", "user": "叶***"}, {"rating": 4, "text": "壶身有点重，滤纸要记得补货。", "date": "2026-03-18", "user": "白***"}],
}


def build_product(seed: dict[str, Any], index: int) -> Product:
    review_samples = PRODUCT_REVIEWS.get(seed["id"], [])
    return Product(
        id=seed["id"],
        title=seed["title"],
        brand=seed["brand"],
        category=seed["category"],
        sub_category=seed["sub"],
        sku=f"SKU-{seed['id'].upper()}",
        price=float(seed["price"]),
        original_price=float(seed["original"]),
        cost=float(seed["cost"]),
        stock=seed["stock"],
        rating=seed["rating"],
        review_count=seed["reviews"],
        selling_points=seed["sps"],
        attributes=seed["attrs"],
        target_audience=seed["audience"],
        comment_summary=seed["summary"],
        review_samples=review_samples,
        accent=seed["accent"],
    )


# ---------------------------------------------------------------------------
# Goals
# ---------------------------------------------------------------------------
def _step(agent_key: str, label: str, critical: bool = True, timeout: int = 25, retries: int = 1) -> dict[str, Any]:
    return {
        "agent_key": agent_key,
        "label": label,
        "critical": critical,
        "timeout_seconds": timeout,
        "max_retries": retries,
    }


GOAL_SEED: list[dict[str, Any]] = [
    {
        "key": "new_launch", "name": "新品上市营销", "icon": "rocket",
        "description": "从画像、卖点、人群到文案、优惠、合规与质检，一次跑通新品首发全链路。",
        "purpose": "为新品制定可执行的首发内容与优惠政策，并在发布前完成合规与质量审查。",
        "pipeline": [
            _step("user_portrait", "用户画像分析"),
            _step("selling_points", "商品卖点抽取"),
            _step("audience_segments", "受众分群", False),
            _step("marketing_copy", "营销文案生成"),
            _step("promo_strategy", "优惠与券策略", False),
            _step("compliance_check", "合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["user_portrait", "selling_points", "marketing_copy", "promo_strategy", "compliance_check", "quality_review"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.22, "personalization": 0.16, "diversity": 0.10, "compliance": 0.12, "efficiency": 0.08, "stability": 0.08, "cost_control": 0.04},
    },
    {
        "key": "winback", "name": "老客召回", "icon": "heart",
        "description": "洞察沉睡/流失原因，用评论证据与私域话术设计低打扰召回。",
        "purpose": "结合生命周期与历史评论，生成召回权益、私域话术与内容，修复信任并促成复购。",
        "pipeline": [
            _step("user_portrait", "用户画像分析"),
            _step("review_insights", "评论洞察", False),
            _step("marketing_copy", "召回内容生成"),
            _step("service_scripts", "私域话术", False),
            _step("promo_strategy", "回归权益", False),
            _step("compliance_check", "合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["user_portrait", "marketing_copy", "service_scripts", "promo_strategy", "compliance_check"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.18, "personalization": 0.20, "diversity": 0.08, "compliance": 0.12, "efficiency": 0.08, "stability": 0.09, "cost_control": 0.05},
    },
    {
        "key": "clearance", "name": "清仓促销", "icon": "tag",
        "description": "围绕库存与价格带设计三段式促销，控制折扣对价格体系的伤害。",
        "purpose": "在限定预算内清理库存，输出促销阶梯、活动节奏、文案与合规审查。",
        "pipeline": [
            _step("selling_points", "库存卖点重构"),
            _step("promo_strategy", "促销与券策略"),
            _step("marketing_copy", "促销文案生成"),
            _step("campaign_plan", "活动节奏", False),
            _step("compliance_check", "价格合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["selling_points", "promo_strategy", "marketing_copy", "campaign_plan", "compliance_check"],
        "weights": {"goal_completion": 0.18, "marketing_quality": 0.20, "personalization": 0.12, "diversity": 0.10, "compliance": 0.16, "efficiency": 0.09, "stability": 0.10, "cost_control": 0.05},
    },
    {
        "key": "pdp_optimize", "name": "商品详情页优化", "icon": "layout",
        "description": "把画像、卖点与评论洞察转成详情页首屏结构、文案与证据。",
        "purpose": "提升详情页转化：用评论证据与卖点排序重整首屏、卖点区与异议回应。",
        "pipeline": [
            _step("user_portrait", "目标用户画像"),
            _step("selling_points", "卖点排序"),
            _step("review_insights", "评论洞察"),
            _step("marketing_copy", "详情页文案"),
            _step("compliance_check", "合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["user_portrait", "selling_points", "review_insights", "marketing_copy", "compliance_check"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.24, "personalization": 0.16, "diversity": 0.06, "compliance": 0.12, "efficiency": 0.08, "stability": 0.09, "cost_control": 0.05},
    },
    {
        "key": "livestream", "name": "直播带货脚本", "icon": "video",
        "description": "生成直播开场、卖点讲解、互动与逼单脚本，并做合规前置审查。",
        "purpose": "为直播场次准备可提词的口播脚本与节奏，避免夸大承诺与价格口径错误。",
        "pipeline": [
            _step("user_portrait", "直播人群画像"),
            _step("selling_points", "讲解卖点"),
            _step("marketing_copy", "直播脚本"),
            _step("campaign_plan", "场次节奏", False),
            _step("compliance_check", "口播合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["user_portrait", "selling_points", "marketing_copy", "campaign_plan", "compliance_check"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.24, "personalization": 0.14, "diversity": 0.08, "compliance": 0.14, "efficiency": 0.08, "stability": 0.08, "cost_control": 0.04},
    },
    {
        "key": "private_domain", "name": "私域社群运营", "icon": "users",
        "description": "设计社群分层、内容节奏、1v1 话术与复购权益，强调低打扰。",
        "purpose": "在微信私域内完成分层触达、内容排期与服务话术，提升复购而不引发退订。",
        "pipeline": [
            _step("user_portrait", "社群画像"),
            _step("audience_segments", "社群分层"),
            _step("service_scripts", "私域话术"),
            _step("marketing_copy", "社群内容"),
            _step("campaign_plan", "7 日排期", False),
            _step("compliance_check", "合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["user_portrait", "audience_segments", "service_scripts", "marketing_copy", "compliance_check"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.18, "personalization": 0.20, "diversity": 0.08, "compliance": 0.14, "efficiency": 0.07, "stability": 0.08, "cost_control": 0.05},
    },
    {
        "key": "free_form", "name": "自由组合任务", "icon": "wand",
        "description": "自己挑选智能体组成流水线，适合验证自定义智能体与特殊任务。",
        "purpose": "按用户选择的智能体与顺序执行，验证自定义能力或完成临时任务。",
        "pipeline": [
            _step("user_portrait", "用户画像分析"),
            _step("marketing_copy", "营销文案生成"),
            _step("compliance_check", "合规审查"),
            _step("quality_review", "质量评审"),
        ],
        "deliverables": ["marketing_copy", "compliance_check", "quality_review"],
        "weights": {"goal_completion": 0.20, "marketing_quality": 0.20, "personalization": 0.15, "diversity": 0.10, "compliance": 0.10, "efficiency": 0.10, "stability": 0.10, "cost_control": 0.05},
    },
]


def _snapshot(agent: AgentDefinition) -> dict[str, Any]:
    return {
        "key": agent.key,
        "name": agent.name,
        "version": agent.version,
        "description": agent.description,
        "category": agent.category,
        "system_prompt": agent.system_prompt,
        "prompt_template": agent.prompt_template,
        "input_schema": agent.input_schema,
        "output_schema": agent.output_schema,
        "model_mode": agent.model_mode,
        "temperature": agent.temperature,
        "timeout_seconds": agent.timeout_seconds,
        "max_retries": agent.max_retries,
        "tools": agent.tools,
        "owner_note": agent.owner_note,
        "simulate_failure": agent.simulate_failure,
    }


def seed_agents(db: Session) -> None:
    for spec in BUILTIN_AGENTS:
        existing = db.query(AgentDefinition).filter(AgentDefinition.key == spec["key"]).first()
        if existing:
            continue
        agent = AgentDefinition(
            key=spec["key"],
            name=spec["name"],
            version=1,
            description=spec["description"],
            category=spec["category"],
            enabled=True,
            is_builtin=True,
            handler_key=spec["handler_key"],
            input_schema=spec["input_schema"],
            output_schema=spec["output_schema"],
            system_prompt=spec["system_prompt"],
            prompt_template=spec["prompt_template"],
            model_mode=spec["model_mode"],
            temperature=spec["temperature"],
            timeout_seconds=spec["timeout_seconds"],
            max_retries=spec["max_retries"],
            tools=spec["tools"],
            owner_note=spec["owner_note"],
        )
        db.add(agent)
        db.flush()
        db.add(
            AgentVersion(
                agent_id=agent.id,
                version=1,
                snapshot=_snapshot(agent),
                note="平台预置版本",
            )
        )


def seed_goals(db: Session) -> None:
    for seed in GOAL_SEED:
        existing = db.query(GoalTemplate).filter(GoalTemplate.key == seed["key"]).first()
        if existing:
            continue
        db.add(
            GoalTemplate(
                key=seed["key"],
                name=seed["name"],
                description=seed["description"],
                purpose=seed["purpose"],
                icon=seed["icon"],
                default_pipeline=seed["pipeline"],
                required_inputs=["user_id", "product_id"],
                deliverables=seed["deliverables"],
                weight_template=seed["weights"],
                is_builtin=True,
            )
        )


def seed_settings(db: Session) -> None:
    if db.get(AppSetting, SETTINGS_KEY) is None:
        defaults = default_settings()
        db.add(AppSetting(key=SETTINGS_KEY, value=defaults, updated_at=now_ms()))


def seed_database(db: Session, *, seed_demo_run: bool = True, latency_override: int | None = 0) -> dict[str, int]:
    created = {"users": 0, "products": 0, "agents": 0, "goals": 0, "demo_runs": 0}
    if db.query(UserProfile).count() == 0:
        for index, seed in enumerate(USER_SEED):
            db.add(build_user(seed, index))
            created["users"] += 1
    if db.query(Product).count() == 0:
        for index, seed in enumerate(PRODUCT_SEED):
            db.add(build_product(seed, index))
            created["products"] += 1
    db.flush()

    before_agents = db.query(AgentDefinition).count()
    seed_agents(db)
    created["agents"] = db.query(AgentDefinition).count() - before_agents

    before_goals = db.query(GoalTemplate).count()
    seed_goals(db)
    created["goals"] = db.query(GoalTemplate).count() - before_goals

    seed_settings(db)
    db.commit()

    if seed_demo_run and db.query(TaskRun).count() == 0:
        # Imported lazily to avoid circular imports at module load time.
        from .orchestrator.engine import create_run, execute_run_sync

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
        execute_run_sync(run.id, latency_override=latency_override)
        created["demo_runs"] = 1
    return created


def clear_runs(db: Session) -> None:
    """Remove only runtime data, keep catalogue seed data (used by tests/demos)."""
    for model in (RunEvent, StepRun, TaskRun):
        db.query(model).delete()
    db.commit()
