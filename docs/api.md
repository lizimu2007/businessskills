# API 参考 · AI Commerce Studio

- Base URL：`http://127.0.0.1:8000/api`
- 内容类型：`application/json; charset=utf-8`
- 交互式文档：`http://127.0.0.1:8000/docs`，OpenAPI：`http://127.0.0.1:8000/api/openapi.json`
- 鉴权：本地模拟环境，无鉴权。
- 分页：`limit`（1–200，默认 50/100 视接口）与 `offset`（≥0）。
- 时间：所有时间戳为 Unix 毫秒（整数）。
- 评分：0–100，四舍五入 1 位小数；权重归一化后和为 1。

## 1. 错误约定

| HTTP | 场景 | 响应体 |
| --- | --- | --- |
| `400` | 业务校验失败（目标不存在、Agent 停用、权重全 0、词表过长等） | `{"detail": "智能体「X」已停用，请先启用或从流水线移除"}` |
| `403` | 修改/删除平台预置 Agent 或预置目标 | `{"detail": "平台预置智能体不可删除"}` |
| `404` | 资源不存在 | `{"detail": "运行不存在：run_xxx"}` |
| `409` | 运行尚未结束，评分未生成 | `{"detail": "任务尚未结束，评分还未生成"}` |
| `422` | Pydantic 请求校验失败 | `{"error":"validation_error","detail":"请求参数校验失败","errors":[{"field":"goal_key","message":"Field required","type":"missing"}]}` |
| `500` | 未处理异常 | FastAPI 默认 500；运行内异常会被捕获并写入运行错误，不伪装成功。 |

> 校验失败时不会创建任务、不会写入半成品步骤；Agent 输出 Schema 校验失败会进入重试/降级，而不是静默丢弃。

## 2. 健康与元信息

### `GET /api/health`

```json
{
  "status": "ok",
  "app": "AI Commerce Studio",
  "version": "1.0.0",
  "time": 1796830773415,
  "database": "sqlite:ok",
  "model_mode": "mock",
  "deepseek_configured": false,
  "counts": {"users": 30, "products": 20, "agents": 11, "goals": 7, "runs": 1, "finished_runs": 1}
}
```

`deepseek_configured` 表示环境变量或设置页是否已有可用 Key；不会返回 Key 明文。

## 3. 用户

### `GET /api/users?q=&city_tier=&lifecycle=&price_band=&limit=50&offset=0`

按姓名、城市、行为摘要、标签、人口属性模糊搜索，支持城市层级、生命周期、价格带过滤。

```json
{
  "items": [
    {
      "id": "u001",
      "name_masked": "林**",
      "gender": "女",
      "age": 28,
      "city": "上海·徐汇区",
      "city_tier": "一线",
      "lifecycle_stage": "高价值",
      "preferred_categories": ["美妆护肤", "咖啡饮品"],
      "price_band": "中高",
      "activity_score": 92,
      "orders_count": 18,
      "total_spend": 12860.0,
      "avg_order_value": 714.0,
      "last_active_days": 2,
      "tags": ["成分党", "熬夜党", "通勤白领"],
      "demographics": {"occupation": "品牌策划", "income": "25-35K"},
      "behavior_summary": "高频复购……",
      "orders": [{"order_id": "SO2026001", "date": "2026-03-01", "amount": 785.4}],
      "reviews": [{"review_id": "RV001", "rating": 5, "text": "……"}],
      "phone_masked": "139****1234",
      "email_masked": "a***00@example.com",
      "consent_marketing": true,
      "created_at": 1796830000000
    }
  ],
  "total": 30,
  "limit": 50,
  "offset": 0
}
```

原始姓名、手机号、邮箱不返回；`name_masked` / `phone_masked` / `email_masked` 为脱敏展示。

### `GET /api/users/{id}` · `POST /api/users` · `PUT /api/users/{id}` · `DELETE /api/users/{id}`

`POST` 请求体（`UserUpsert`）：

```json
{
  "name": "测试用户",
  "gender": "女",
  "age": 29,
  "city": "上海",
  "city_tier": "一线",
  "lifecycle_stage": "活跃",
  "preferred_categories": ["美妆护肤"],
  "price_band": "中",
  "activity_score": 72,
  "tags": ["成分党"],
  "consent_marketing": true,
  "phone": "13800138000",
  "email": "test@example.com"
}
```

返回 `201` + 用户对象。删除返回 `204`。

### `POST /api/users/import`

```json
{
  "items": [
    {"name": "导入用户", "city_tier": "一线", "tags": ["成分党"]},
    {"age": 30}
  ],
  "dry_run": true
}
```

```json
{
  "imported": 1,
  "skipped": 1,
  "errors": ["第 2 条：1 validation error for UserUpsert\nname\n  Field required ..."],
  "preview": [{"name_masked": "导**", "city_tier": "一线", "lifecycle_stage": "活跃", "price_band": "中", "tags": ["成分党"]}]
}
```

`dry_run=true` 只校验、不写库；重复 `id` 跳过并给出原因。

## 4. 商品

### `GET /api/products?q=&category=&brand=&limit=50&offset=0`

```json
{
  "items": [
    {
      "id": "p001",
      "title": "微囊咖啡因精华液",
      "brand": "澄野",
      "category": "美妆护肤",
      "sub_category": "面部精华",
      "sku": "SKU-P001",
      "price": 269.0,
      "original_price": 329.0,
      "cost": 96.0,
      "stock": 320,
      "rating": 4.8,
      "review_count": 1286,
      "selling_points": ["微囊包裹咖啡因", "5%烟酰胺复配", "28天稳定肤感", "无酒精香精"],
      "attributes": {"规格": "30ml", "核心成分": "咖啡因+烟酰胺"},
      "target_audience": ["成分党", "熬夜党", "通勤白领"],
      "comment_summary": "好评集中在提亮与肤感稳定……",
      "review_samples": [{"rating": 5, "text": "连续用了三周……", "date": "2026-04-02"}],
      "accent": "#C2410C",
      "created_at": 1796830000000
    }
  ],
  "total": 20,
  "limit": 50,
  "offset": 0
}
```

`POST /api/products`、`PUT /api/products/{id}`、`DELETE /api/products/{id}`、`POST /api/products/import` 与用户接口对称。

## 5. 智能体

### `GET /api/agents?q=&category=&enabled=`

```json
[
  {
    "id": "ag_xxx",
    "key": "user_portrait",
    "name": "用户画像分析",
    "version": 1,
    "description": "把脱敏用户档案转成可执行的消费人格……",
    "category": "洞察",
    "enabled": true,
    "is_builtin": true,
    "handler_key": "user_portrait",
    "input_schema": {"type": "object", "required": ["user", "product"]},
    "output_schema": {"type": "object", "required": ["persona_name", "..."]},
    "system_prompt": "你是资深电商用户研究员……",
    "prompt_template": "请分析以下用户……",
    "model_mode": "inherit",
    "temperature": 0.4,
    "timeout_seconds": 20,
    "max_retries": 1,
    "tools": ["user_profile_db", "order_history"],
    "owner_note": "平台预置智能体……",
    "simulate_failure": "none",
    "created_at": 1796830000000,
    "updated_at": 1796830000000
  }
]
```

### `POST /api/agents`

```json
{
  "name": "渠道文案体检",
  "description": "检查渠道适配",
  "category": "自定义",
  "input_schema": {"type": "object", "properties": {}},
  "output_schema": {
    "type": "object",
    "required": ["summary", "tips"],
    "properties": {
      "summary": {"type": "string"},
      "tips": {"type": "array", "items": {"type": "string"}}
    }
  },
  "system_prompt": "你是一名渠道审核专家，只输出 JSON。",
  "prompt_template": "请检查 {{ channel }} 渠道：{{ json:product }}",
  "model_mode": "inherit",
  "temperature": 0.3,
  "timeout_seconds": 10,
  "max_retries": 1,
  "tools": ["channel_specs"],
  "simulate_failure": "none"
}
```

返回 `201` + Agent。自定义 Agent 的 `handler_key` 固定为 `generic`；key 自动生成/去重。
Schema 本身非法返回 `400`；输出 Schema 顶层 `type` 必须是 `object`。

### `PUT /api/agents/{id}` / `PATCH /api/agents/{id}`

- 修改内容字段：`version + 1`，写入 `agent_versions` 快照；`version_note` 可选。
- 仅 `enabled`：只切换启停，不升级版本。
- 预置 Agent 只允许 PATCH `enabled`；修改内容返回 `403`。

### `DELETE /api/agents/{id}`

仅自定义 Agent；预置返回 `403`。删除不影响历史运行快照。

### `POST /api/agents/{id}/clone`

返回 `201` + 新 Agent（名称追加「（副本）」，`simulate_failure` 重置为 `none`，key 唯一）。

### `GET /api/agents/{id}/versions`

```json
[
  {"id": "agv_xxx", "agent_id": "ag_xxx", "version": 2, "snapshot": {"name": "...", "output_schema": {}}, "note": "补充渠道规则", "created_at": 1796830000000}
]
```

### `POST /api/agents/{id}/test`

```json
{
  "input": {"channel": "小红书", "copies_count": 3},
  "mode": "inherit"
}
```

`mode`: `inherit | mock | deepseek`。未提供的 `user` / `product` 会自动填入种子数据。测试运行不写入任务历史。

响应：

```json
{
  "ok": true,
  "provider": "mock",
  "model": "mock-rules-v1",
  "fallback": false,
  "fallback_reason": "",
  "latency_ms": 12,
  "tokens": 1280,
  "cost": 0.00128,
  "output": {"summary": "……", "tips": ["……"]},
  "schema_valid": true,
  "schema_errors": [],
  "logs": [{"ts": 1796830000000, "level": "info", "message": "输入 Schema 校验通过"}],
  "error": ""
}
```

若 DeepSeek 未配置或调用失败：`ok` 仍可能为 `true`（Mock 产物），但 `fallback=true` 且 `fallback_reason` 明确说明降级；`provider` 为 `mock`。
若输出 Schema 不通过：`ok=false`、`schema_valid=false`、`error` 与 `schema_errors` 给出原因。

## 6. 工作目的

### `GET /api/goals`

```json
[
  {
    "id": "goal_xxx",
    "key": "new_launch",
    "name": "新品上市营销",
    "description": "从画像、卖点、人群到文案、优惠、合规与质检……",
    "purpose": "为新品制定可执行的首发内容与优惠政策……",
    "icon": "rocket",
    "default_pipeline": [
      {"agent_key": "user_portrait", "label": "用户画像分析", "critical": true, "timeout_seconds": 25, "max_retries": 1}
    ],
    "required_inputs": ["user_id", "product_id"],
    "deliverables": ["user_portrait", "selling_points", "marketing_copy", "promo_strategy", "compliance_check", "quality_review"],
    "weight_template": {"goal_completion": 0.2, "marketing_quality": 0.22, "...": 0.1},
    "is_builtin": true,
    "created_at": 1796830000000
  }
]
```

### `GET /api/goals/{id_or_key}`

支持按数据库 id 或业务 key（如 `new_launch`）查询。

### `POST /api/goals`

```json
{
  "name": "会员日专属组合",
  "description": "会员日的内容与权益组合",
  "purpose": "为会员日生成专属内容与复购权益",
  "icon": "wand",
  "default_pipeline": [
    {"agent_key": "user_portrait", "critical": true},
    {"agent_key": "marketing_copy", "critical": true},
    {"agent_key": "quality_review", "critical": true}
  ],
  "deliverables": ["user_portrait", "marketing_copy"],
  "weight_template": {"goal_completion": 1}
}
```

返回 `201`；权重会归一化。流水线为空或 Agent 不存在返回 `400`。
`PUT /api/goals/{id}` 仅自定义目标可用；`DELETE` 删除自定义目标。

## 7. 任务运行

### `POST /api/runs`

Query：`execute=async`（默认，202 + 后台执行）或 `execute=sync`（测试/脚本，完成后返回）。

```json
{
  "goal_key": "new_launch",
  "user_id": "u001",
  "product_id": "p001",
  "channel": "小红书",
  "tone": "真诚种草",
  "budget": 5000,
  "compute_budget": 0.05,
  "copies_count": 5,
  "pipeline": [
    {"agent_key": "user_portrait", "critical": true, "timeout_seconds": 20, "max_retries": 1},
    {"agent_key": "marketing_copy", "critical": true},
    {"agent_key": "compliance_check", "critical": true},
    {"agent_key": "quality_review", "critical": true}
  ],
  "weights": {
    "goal_completion": 0.2,
    "marketing_quality": 0.2,
    "personalization": 0.15,
    "diversity": 0.1,
    "compliance": 0.1,
    "efficiency": 0.1,
    "stability": 0.1,
    "cost_control": 0.05
  }
}
```

- `pipeline` 省略时使用目标模板；最多 12 步；重复 Agent 自动生成唯一 `step_key`。
- `weights` 可省略（用目标模板），服务端归一化；全 0 返回 `400`。
- 默认异步执行并返回 `202`：

```json
{
  "id": "run_ab12cd34ef",
  "goal_key": "new_launch",
  "goal_name": "新品上市营销",
  "status": "pending",
  "progress": 0,
  "pipeline_snapshot": [{"step_key": "user_portrait", "agent_key": "user_portrait", "label": "用户画像分析", "critical": true, "timeout_seconds": 20, "max_retries": 1, "agent_version": 1}],
  "weights": {"goal_completion": 0.2, "...": 0.1},
  "model_mode_requested": "mock",
  "model_mode_used": "",
  "score_total": null,
  "created_at": 1796830000000
}
```

`user_id` / `product_id` 不存在、`goal_key` 不存在、Agent 停用 → `400`。

### `GET /api/runs?status=&goal_key=&q=&limit=50&offset=0`

```json
{"items": [{"id": "run_xxx", "status": "success", "score_total": 97.2, "goal_name": "新品上市营销", "...": "..."}], "total": 1, "limit": 50, "offset": 0}
```

### `GET /api/runs/{id}`

返回 `RunOut` + `steps[]` + `scorecard` + `metrics[]`。步骤包含：

```json
{
  "id": "step_xxx",
  "step_index": 3,
  "step_key": "marketing_copy",
  "agent_key": "marketing_copy",
  "agent_name": "营销文案生成",
  "agent_version": 1,
  "label": "营销文案生成",
  "critical": true,
  "status": "success",
  "progress": 100,
  "attempts": 1,
  "max_retries": 1,
  "started_at": 1796830000100,
  "finished_at": 1796830000250,
  "latency_ms": 150,
  "tokens": 3080,
  "cost": 0.00412,
  "input_snapshot": {"user_id": "u001", "product_id": "p001", "channel": "小红书", "prior_step_keys": ["user_portrait", "selling_points"], "...": "..."},
  "output": {"copies": [{"title": "...", "body": "...", "cta": "...", "angle": "痛点切入"}]},
  "logs": [{"ts": 1796830000100, "level": "info", "message": "步骤 4/7 开始……"}],
  "error": "",
  "degraded": false,
  "fallback_reason": "",
  "model_used": "mock"
}
```

### `GET /api/runs/{id}/steps`

```json
{
  "items": [{"...": "StepRun"}],
  "scorecards": [{"scope": "step", "step_id": "step_xxx", "total": 96.2, "components": [{"key": "output_completeness", "score": 100, "weight": 0.4}], "explanation": "步骤分 = ..."}]
}
```

### `GET /api/runs/{id}/score`

```json
{
  "scorecard": {
    "id": "sc_xxx",
    "run_id": "run_xxx",
    "scope": "task",
    "total": 97.2,
    "grade": "S",
    "weights": {"goal_completion": 0.2, "marketing_quality": 0.22},
    "components": [
      {
        "key": "goal_completion",
        "label": "目标达成",
        "score": 100.0,
        "weight": 0.2,
        "weighted": 20.0,
        "formula": "100 × (0.60 × 交付物齐全率 + 0.40 × Schema 通过率)",
        "inputs": {"deliverables_required": 6, "present": 6, "schema_pass": 7, "schema_total": 7},
        "deductions": [],
        "evidence": []
      }
    ],
    "formula_version": "v1.0",
    "explanation": "总分 = 0.200×目标达成(100.0) + … = 97.2"
  },
  "metrics": [{"key": "diversity", "score": 79.1, "weight": 0.1, "inputs": {"distinct_2gram_ratio": 0.66, "avg_pairwise_jaccard": 0.27}, "deductions": [{"reason": "...", "points": 11.9, "evidence": "..."}]}],
  "step_cards": [{"scope": "step", "total": 96.2, "...": "..."}],
  "formula_version": "v1.0"
}
```

运行中且尚未生成评分时返回 `409`。

### `POST /api/runs/{id}/score/recompute`（`PUT` 同义）

```json
{"weights": {"goal_completion": 0.5, "diversity": 0.5}}
```

返回同 `GET /score` 的结构；总分按新权重重算并持久化，`run.weights`、`run.score_total` 同步更新。权重会归一化，负值被忽略，全 0 返回 `400`。运行中调用返回 `409`。

### `GET /api/runs/{id}/export?format=json|csv`

- `json`：`application/json` 附件，包含 `run`（含 steps/scorecard/metrics）、顶层 `scorecard`、`metrics`、`step_scorecards`、`formula_version`、`exported_at`。
- `csv`：UTF-8 BOM，列：`scope,step_key,metric_key,label,weight,score,weighted,formula,inputs,deductions`。任务行 8 行 + 每个步骤 4 行。`Σ weighted` 与总分一致。

### `POST /api/runs/{id}/rerun`

按原配置创建新运行（新的 id、重新执行），返回 `202` + 新运行；不覆盖原历史。

### `GET /api/runs/compare?base_id=run_a&target_id=run_b`

```json
{
  "base": {"...": "RunDetail"},
  "target": {"...": "RunDetail"},
  "component_diff": [
    {"key": "marketing_quality", "label": "营销质量", "base_score": 100.0, "target_score": 88.0, "delta": -12.0, "base_weight": 0.22, "target_weight": 0.2}
  ],
  "total_diff": -4.3,
  "step_latency_diff": [
    {"step_key": "user_portrait", "label": "用户画像分析", "base_latency_ms": 182, "target_latency_ms": 210, "delta_ms": 28, "base_status": "success", "target_status": "success"}
  ]
}
```

### `GET /api/runs/{id}/events`（SSE）

`Content-Type: text/event-stream`。支持 `?after=<last_event_id>` 与 `Last-Event-ID`（本项目以 `after` 为准）。事件格式：

```
id: 42
event: step_finished
data: {"id":42,"type":"step_finished","step_id":"step_x","message":"步骤完成：营销文案生成（success）","payload":{"status":"success","latency_ms":180},"created_at":1796830000200}

event: heartbeat
data: {"status":"running","progress":57,"time":1796830000300}

event: stream_end
data: {"status":"success","progress":100}
```

运行结束且没有新事件后发送 `stream_end` 并关闭；前端默认使用 1.2s 轮询作为主通道，SSE 供需要实时流的客户端使用。

## 8. 设置

### `GET /api/settings`

```json
{
  "model_mode": "mock",
  "deepseek_model": "deepseek-chat",
  "deepseek_base_url": "https://api.deepseek.com",
  "deepseek_configured": true,
  "deepseek_api_key_set": true,
  "deepseek_api_key_hint": "设置页 · ****7890",
  "deepseek_key_source": "settings",
  "temperature": 0.4,
  "mock_latency_ms": 260,
  "default_budget": 5000.0,
  "default_compute_budget": 0.05,
  "latency_budget_ms": 90000,
  "weights": {"goal_completion": 0.2, "marketing_quality": 0.2, "personalization": 0.15, "diversity": 0.1, "compliance": 0.1, "efficiency": 0.1, "stability": 0.1, "cost_control": 0.05},
  "compliance_words": ["治疗", "治愈", "刷单", "返现"],
  "absolute_words": ["最好", "最佳", "第一品牌", "100%", "唯一"],
  "channels": ["小红书", "抖音", "微信", "电商详情页", "直播间", "短信"],
  "tones": ["真诚种草", "专业理性", "高级质感", "活泼俏皮", "温情陪伴", "紧迫促销"],
  "updated_at": 1796830000000
}
```

`deepseek_api_key_hint` 是掩码；`deepseek_key_source` 为 `env / settings / none`。环境变量优先于设置页保存的 Key。

### `PUT /api/settings`

所有字段可选：

```json
{
  "model_mode": "deepseek",
  "deepseek_model": "deepseek-chat",
  "deepseek_base_url": "https://api.deepseek.com",
  "deepseek_api_key": "sk-...",
  "temperature": 0.6,
  "mock_latency_ms": 180,
  "weights": {"compliance": 0.4, "marketing_quality": 0.6},
  "absolute_words": ["最好", "第一品牌"],
  "compliance_words": ["治疗", "返利"]
}
```

- 权重归一化；全 0 返回 `400`。
- 词表去重、去空、最多 300 条。
- `deepseek_base_url` 必须以 `http://` 或 `https://` 开头。
- `deepseek_api_key` 可选：非空时写入加密存储（Windows DPAPI；其他平台带标记的本地编码）；发送空字符串 `""` 清除设置页保存的 Key。响应只返回掩码与来源，**永不返回明文**；Key 也不会进入运行产物、日志或导出。
- 环境变量 `DEEPSEEK_API_KEY` 优先于设置页保存的 Key。

### `POST /api/settings/test-deepseek`

测试连接，不保存 Key：

```json
{
  "api_key": "sk-...",
  "base_url": "https://api.deepseek.com",
  "model": "deepseek-chat"
}
```

`api_key` 省略时使用当前已配置的 Key。响应：

```json
{"ok": true, "model": "deepseek-chat", "latency_ms": 842, "message": "连接成功，模型返回：..."}
```

未配置 Key 时返回 `400`；网络错误/超时/HTTP 非 200/非 OpenAI 兼容结构时返回 `ok=false` 与可读 `message`，不会静默降级。


## 9. 评分口径速查

```
总分 = 0.20×目标达成 + 0.20×营销质量 + 0.15×个性化 + 0.10×多样性
     + 0.10×合规 + 0.10×效率 + 0.10×稳定性 + 0.05×成本控制
```

权重可改，服务端归一化。所有分项与扣分证据可在 `GET /api/runs/{id}/score` 与导出报告中获得。详见 [architecture.md](./architecture.md#6-评分引擎)。
