# 架构设计 · AI Commerce Studio

> 一个可本地完整运行的“模拟 AI 电商平台”：可插拔智能体 + 串行任务编排 + 透明、可复算的量化评分。
> 默认 Mock LLM 无需任何 API Key；DeepSeek 只作为可选的真实模型通道，失败时显式降级。

## 1. 设计目标与非目标

**目标**

- 无 Key、无外网也能跑通完整链路，并产生有区分度、可解释的结果。
- 智能体可注册、可版本化、可单独测试、可编排；输入输出受 JSON Schema 约束。
- 每一次运行都留下输入快照、步骤日志、结构化产物、token/成本/时延、分项指标、扣分证据与总分。
- 评分是确定性计算，不是随机数；权重可改、总分可重算、报告可导出、运行可对比。
- 关键步骤失败即失败；非关键步骤失败显式降级并继续，二者都进入稳定性评分。

**非目标**

- 不接真实支付、不真实下单、不发送真实营销消息。
- 不是生产级多租户系统：无登录鉴权、无队列、无分布式执行。
- 不追求推荐/文案的真实商业效果，重点是可观测的 Agent 工程结构。

## 2. 系统总览

```mermaid
flowchart LR
  subgraph Browser["React SPA :5173"]
    W[工作台] --> R[运行详情]
    A[智能体管理] --> R
    C[用户与商品] --> W
    H[任务历史] --> R
    R --> CMP[运行对比]
    S[设置]
  end

  subgraph API["FastAPI :8000"]
    RT[/REST + SSE/] --> ORC[Orchestrator]
    ORC --> REG[Agent Registry]
    REG --> MOCK[Mock LLM<br/>确定性规则]
    REG --> DS[DeepSeek Adapter]
    ORC --> SC[Scoring Engine]
    SC --> DB[(SQLite)]
    ORC --> DB
  end

  Browser <-->|JSON / SSE| API
  DS -. 失败时显式降级 .-> MOCK
```

| 层 | 目录 | 职责 |
| --- | --- | --- |
| API | `backend/app/api/` | REST、参数校验、错误码、SSE、导出 |
| 编排 | `backend/app/orchestrator/engine.py` | 创建运行、步骤状态机、超时/重试/降级、事件流 |
| 评分 | `backend/app/orchestrator/scoring.py` | 8 项任务指标、步骤评分、权重归一化、重算 |
| Agent | `backend/app/agents/` | 统一运行时、注册表、Prompt 渲染、Mock/DeepSeek、Schema 校验 |
| 数据 | `backend/app/models.py`、`database.py`、`seed.py` | SQLAlchemy 模型、SQLite、中文种子数据 |
| 前端 | `frontend/src/` | 六个页面、ECharts、轮询、导出与对比 |

## 3. 数据模型

```mermaid
erDiagram
  USER_PROFILES ||--o{ TASK_RUNS : "snapshot"
  PRODUCTS ||--o{ TASK_RUNS : "snapshot"
  GOAL_TEMPLATES ||--o{ TASK_RUNS : "goal_key"
  TASK_RUNS ||--|{ STEP_RUNS : contains
  TASK_RUNS ||--o{ METRIC_RECORDS : has
  TASK_RUNS ||--o{ SCORE_CARDS : has
  TASK_RUNS ||--o{ RUN_EVENTS : emits
  AGENT_DEFINITIONS ||--o{ AGENT_VERSIONS : versions
  AGENT_DEFINITIONS ||--o{ STEP_RUNS : "referenced by id"
  APP_SETTINGS
```

核心表：

- `user_profiles`：30 个中文画像，含城市层级、生命周期、偏好类目、价格带、活跃度、订单/行为/评论摘要、标签。API 响应只暴露 `name_masked`、`phone_masked`、`email_masked`。
- `products`：20 个商品，含卖点、属性、价格/成本/库存、评分、评论摘要与评论样本。
- `agent_definitions` / `agent_versions`：名称、版本、输入/输出 JSON Schema、系统提示词、提示词模板、模型模式、温度、超时、重试、工具、故障注入标记；每次内容修改追加版本快照。
- `goal_templates`：工作目的、默认流水线、交付物、权重模板。
- `task_runs`：输入/流水线快照、状态、进度、模型模式、token/成本/时延、总分、错误。
- `step_runs`：步骤索引、Agent 版本、critical 标记、状态/进度、尝试次数、日志、输入快照、结构化产物、错误、降级原因、模型来源。
- `metric_records` / `score_cards`：任务与步骤的分项指标、公式、输入值、扣分、证据、权重与总分。时间统一为 Unix 毫秒，避免时区歧义。

## 4. Agent 框架

### 4.1 统一接口

```python
AgentExecution = registry.execute(
    agent,            # AgentDefinition（内置或自定义）
    step_input,       # 标准上下文 + prior_steps
    settings=settings,
    mode_override=None,
    timeout_override=...,
)
```

执行顺序：

1. 校验 Agent 的 **输出 Schema 本身**是否合法。
2. 校验步骤输入是否满足 **输入 Schema**。
3. 处理故障注入（`error / timeout / invalid_schema`，仅模拟环境）。
4. 渲染 Prompt：支持 `{{ input }}`、`{{ json:user }}`、`{{ user.tags }}`、`{{ steps.marketing_copy.copies[0].title }}` 等路径。
5. 调统一 LLM 通道（Mock 或 DeepSeek），强制/期望 JSON 输出。
6. 校验输出 Schema；DeepSeek 输出不合法时尝试一次 Mock 回退并标记 `fallback=true`。
7. 返回结构化 `AgentExecution`：产物、provider、token、成本、时延、日志、校验错误。

### 4.2 Mock LLM：确定性规则生成器

`backend/app/agents/mock_generators.py` 为 11 个内置 Agent 分别实现规则/模板生成器：

- 输入来自实际用户、商品、目标、渠道、语气、预算、前序产物。
- 种子由「Agent key + user id + product id + goal + prior keys」哈希得到；**相同输入必得相同结果**，不同输入会切换模板、角度、数值。
- 营销文案按 8 个角度（痛点/场景/利益/参数/口碑/稀缺/认同/对比）轮换，按渠道约束标题与正文长度，覆盖商品卖点，并注入画像标签、生命周期与价格带证据。
- 受众分群使用种子人群的真实聚合统计（城市层级、生命周期、价格带、Top 标签）。
- 自定义 Agent 使用 schema-driven 生成器：递归根据输出 JSON Schema 构造合法结构，并把商品/用户上下文写入文本；这使得任意自定义 Schema 都能被测试运行。
- 没有随机数、没有网络请求；延迟仅由设置中的 `mock_latency_ms` 控制，便于可视化。

### 4.3 DeepSeek 适配与降级契约

```mermaid
stateDiagram-v2
  [*] --> ResolveMode
  ResolveMode --> Mock: mode=mock
  ResolveMode --> DeepSeek: mode=deepseek
  DeepSeek --> Success: HTTP 200 + JSON
  DeepSeek --> MockFallback: 无 Key / 超时 / 网络错误 / 非 JSON
  DeepSeek --> MockFallback: 输出未通过 Schema
  MockFallback --> Success: 使用 Mock 产物
  MockFallback --> Failure: Mock 也失败
  Success --> [*]
  Failure --> [*]
```

降级是**显式**的：

- `step.degraded=true`、`fallback_reason` 写入步骤。
- 日志中写明原因（如未配置 `DEEPSEEK_API_KEY`），产物的 provider 变为 `mock`。
- 运行状态变为 `degraded`（若任务继续完成），稳定性评分扣分。
- 绝不把 Mock 产物标记为 DeepSeek 成功。

### 4.4 版本化

- 修改自定义 Agent 的内容字段 → `version + 1` → 写入 `agent_versions` 快照。
- 仅启停（`PATCH enabled`）不产生新版本。
- 平台预置 Agent 只可启停、测试、复制；复制出的自定义 Agent 可编辑/删除。
- 历史步骤保存 agent 名称/版本/流水线快照，删除 Agent 不影响历史运行。

## 5. 任务编排

### 5.1 创建

`POST /api/runs` 会：

1. 校验目标、用户、商品、流水线；解析每个步骤的 Agent、关键标记、超时、重试。
2. 对重复 Agent 生成唯一 `step_key`（`marketing_copy`、`marketing_copy_2`）。
3. 冻结输入快照（用户/商品/目标/参数）、人群聚合统计、同类候选商品、默认模型模式。
4. 写入 `task_runs` 与 `step_runs`（pending），产生 `run_created` 事件。

### 5.2 执行状态机

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> running
  running --> success: 全部步骤 success
  running --> degraded: 至少一个非关键步骤 degraded
  running --> failed: 关键步骤 failed
  success --> [*]
  degraded --> [*]
  failed --> [*]
```

- 串行执行，后续步骤通过 `prior_steps` 引用前序产物。
- 每次尝试独立计时；`attempts = 1 + max_retries`。
- 超时由线程 Future 强制中止等待，并记录 `步骤超时（>Ns）`；不会阻塞后续流程。
- 关键步骤失败：`failed`，剩余步骤保持 `pending`，任务立即失败，仍计算评分。
- 非关键步骤失败：生成带 `_degraded=true` 的显式占位产物，标记 `degraded` 并继续。
- 运行进度按“已有结果的步骤数 / 总步骤数”推进；成功/降级完成时 100%。

### 5.3 后台执行与实时性

- API 默认返回 202 并用 daemon 线程执行；`?execute=sync` 供测试/脚本同步执行。
- 前端运行详情在 `pending/running` 期间每 1.2s 轮询详情与评分。
- 同时提供 `GET /api/runs/{id}/events` SSE：按 `Last-Event-ID`/`after` 增量推送 `run_started / step_started / step_attempt / step_finished / score_computed / run_finished` 等事件。
- 每个步骤的日志持久化在 `step_runs.logs`，而事件流持久化在 `run_events`，均可重启后查询。

## 6. 评分引擎

### 6.1 默认权重（归一化）

| 指标 | 默认权重 | 数据来源 |
| --- | --- | --- |
| 目标达成 | 20% | GoalTemplate deliverables、输出 Schema |
| 营销质量 | 20% | 文案、卖点、CTA、渠道长度 |
| 个性化 | 15% | 画像类目/标签/价格带/生命周期命中 |
| 多样性 | 10% | distinct-2gram、两两 Jaccard |
| 合规 | 10% | 绝对化词、敏感词、夸大承诺、价格口径 |
| 效率 | 10% | 总时延 / 时延预算 |
| 稳定性 | 10% | 步骤成功率、降级、失败、重试 |
| 成本控制 | 5% | 估算成本 / 算力预算 |

权重可以任意配置；服务端 `normalize_weights()` 会将 8 个 key 归一化到和为 1，并保底回退默认值。

### 6.2 公式

- **目标达成** = `100 × (0.60 × 交付物齐全率 + 0.40 × Schema 通过率)`；降级产物按 0.5 计入。
- **营销质量** = `100 × (0.45 × 卖点覆盖率 + 0.30 × CTA 完整率 + 0.25 × 渠道长度适配率)`。
- **个性化** = `100 × (0.35 × 类目命中 + 0.35 × 标签命中率 + 0.15 × 价格带命中 + 0.15 × 生命周期命中)`。
- **多样性** = `100 × (0.55 × distinct-2gram + 0.45 × (1 − 平均两两 Jaccard))`。
- **合规** = `max(0, 100 − Σ扣分)`：绝对化 8、敏感词 15、夸大承诺 12、价格不一致 20。
- **效率** = `max(0, 100 − 50 × min(1.5, 总时延/预算) ÷ 1.5)`。
- **稳定性** = `clamp(0, 100, 100 × (成功数 + 0.5×降级数)/步骤数 − 8×降级 − 18×失败 − 5×重试)`；pending 视为失败扣分。
- **成本控制** = `max(0, 100 − 40 × min(1, 成本/算力预算) − 60 × max(0, 成本/算力预算 − 1))`。
- **总分** = `Σ 归一化权重 × 指标得分`；四舍五入到 1 位小数；等级 S≥92 / A≥85 / B≥75 / C≥65 / D<65。

每个指标都返回：得分、权重、加权分、公式、原始输入、证据、扣分条目（原因/分值/证据）。`ScoreCard.explanation` 保留完整代入式，例如：

```
总分 = 0.200×目标达成(100.0) + 0.220×营销质量(100.0) + … = 97.2
```

### 6.3 可复算与重算

- 指标分只依赖运行数据（产物、步骤、设置中的词表与预算），不依赖权重。
- `POST /api/runs/{id}/score/recompute`：用新权重归一化后重新计算任务总分、更新 `ScoreCard`/`MetricRecord`/`run.weights`/`run.score_total`。
- 步骤级评分独立：产物完整 40%、运行稳定 25%、步骤时延 20%、模型可信 15%；保存为 `scope=step` 的 `ScoreCard`。
- 导出 JSON 与 CSV 使用同一份 `ScoreCard`，可逐项核对；CSV 的 `weighted` 之和与总分一致。

### 6.4 合规证据

`backend/app/compliance.py` 是可复用的规则扫描器：

- 扫描时排除合规/质量评审自身的引用文本，避免“合规报告里引用违规词”被二次扣分。
- 价格一致性只检查营销文案，不扫描优惠策略/活动预算（其中“22 元”是券面额，不是商品价格）。
- 每个命中记录词、类型、步骤、字段路径、片段、扣分与修改建议。

## 7. 持久化与一致性

- SQLite 文件默认在 `backend/data/app.db`；启动时 `create_all` 并幂等补齐种子数据。
- 所有运行、步骤、产物、日志、指标、评分、自定义 Agent 与设置均持久化；刷新/重启后仍可查询。
- 首次启动写入 30 用户 / 20 商品 / 11 Agent / 7 目标 / 默认设置，并执行一次完整“新品上市营销”演示，写入运行历史。
- 时间戳统一为毫秒整数；JSON 字段由 SQLAlchemy 序列化。
- SQLite 开启 WAL 与外键；后台线程使用独立 Session；前端查询使用短 Session。
- 重置：删除 `backend/data/app.db*` 并重启，或设置 `RESET_DB_ON_START=true`（谨慎），或运行：
  `cd backend && .venv/bin/python -c "from app.database import drop_all, create_all; drop_all(); create_all()"`。

## 8. 前端

- React 18 + TypeScript + Vite + Tailwind CSS + ECharts。
- 左侧导航 + 顶栏 + 主工作区；移动端侧栏抽屉。
- 页面：工作台、运行详情、智能体管理、用户与商品、任务历史、运行对比、设置、404。
- 运行详情：左侧时间线、中间产物/日志/输入快照 Tab、右侧评分面板（仪表、雷达、横向条形、成本/时延、扣分、公式明细、权重弹窗）。
- 所有列表都有加载、错误、空状态；没有占位按钮。
- `EChart` 封装统一处理 resize 与 dispose。
- 开发环境 Vite 将 `/api` 代理到 `127.0.0.1:8000`，因此前端代码不写死接口地址。

## 9. 安全、隐私与合规边界

- 用户手机号/邮箱/姓名在入库时即脱敏；运行输入快照只含脱敏字段。
- API Key 可通过环境变量 `DEEPSEEK_API_KEY` 或设置页「快捷接入」配置。设置页写入只发生在 `PUT /api/settings` 的请求体；服务端使用 Windows DPAPI 按当前用户加密（非 Windows 使用带标记的 base64 本地编码），单独存于 `AppSetting("deepseek_api_secret")`。
- `GET /api/settings` 与健康检查只返回 `deepseek_api_key_set`、掩码 hint、来源与 `deepseek_configured`，永不返回明文；运行产物、日志、事件、导出报告均不包含 Key。环境变量优先于设置页保存的 Key。
- CORS 默认仅允许本地 5173。
- 所有营销内容为模拟生成，不发送任何真实消息。
- 合规词表可配置；扣分是提示性的，不构成法律意见。

## 10. 测试策略

- `tests/test_agents.py`：预置注册表、Mock 确定性/输入敏感性、Schema 校验、故障注入、CRUD/复制/版本/预置保护。
- `tests/test_orchestration.py`：新品上市 7 步成功、产物、进度、持久化、非关键开关、重复 Agent 唯一 key。
- `tests/test_scoring.py`：8 项指标、权重归一化、改权重重算、多样性真实计算、合规证据与扣分。
- `tests/test_fallback.py`：无 Key 显式降级、API 失败降级、DeepSeek 非法 Schema 回退、关键失败、非关键降级、步骤超时。
- `tests/test_api.py`：健康/种子计数、主流程、导出 JSON/CSV 一致性、重算、对比、SSE、重跑、设置、自定义 Agent 加入流水线、导入校验与错误码。
- 前端通过 `tsc --noEmit` 与 `vite build`；截图脚本用 Playwright 在真实浏览器中验收。
- `frontend/scripts/ui-smoke.mjs`：启动任务、权重重算、UI 创建自定义 Agent、加入流水线并成功运行。
- `frontend/scripts/ui-checks.mjs`：用户详情抽屉脱敏、Agent 版本/单测、设置保存、历史勾选对比、移动端 390px 无横向溢出。
- `frontend/scripts/capture.mjs`：生成 10 张真实页面截图，并在有页面错误时失败。

## 11. 已知限制

- 单机 SQLite + 线程执行，不支持多实例/断点续跑/任务取消。
- 无鉴权与租户隔离，仅适合本地演示。
- SSE 采用数据库轮询实现，非事件总线；长连接场景需替换为 Redis/Kafka。
- Token 与成本为估算值（Mock 按文本长度、DeepSeek 按公开价格与 usage），不是账单。
- 自定义 Agent 的 Mock 由 Schema 驱动，文本质量有限；真实质量需 DeepSeek。
- `create_all` 而非 Alembic 迁移，升级模型需要手动迁移或重建数据库。
- 浏览器截图依赖 Playwright Chromium，非运行应用的硬依赖。

## 12. 扩展点

- 新增内置 Agent：在 `agents/builtin.py` 注册 spec + 在 `mock_generators.py` 增加生成器 + 在 `agents/llm.py` 注册 purpose。
- 新增真实模型：实现与 `DeepSeekLLM.generate` 相同的签名，在 `run_llm` 中增加 provider 分支；保持“失败必须显式 fallback”契约。
- 新增指标：在 `scoring.py` 增加 component 并加入 `WEIGHT_KEYS`，前端权重编辑器与图表自动适配。
- 新增导出格式：扩展 `/api/runs/{id}/export`。
- 接入队列：把 `start_run_background` 替换为 Celery/RQ，步骤执行逻辑不变。

## 13. 免安装打包模式

`backend/run_app.py` 是打包版入口：选择空闲端口、打开浏览器、启动 Uvicorn；PyInstaller 将 Python 运行时、后端、`frontend/dist` 一并封装进 `release/AICommerceStudio.exe`。

- 前端由 FastAPI 同源提供：`/` 返回 `index.html`，`/assets/*` 静态资源，未知非 API 路径回退到 SPA（支持 `/runs/:id` 直接刷新）。
- 打包版数据目录为 `%LOCALAPPDATA%\AICommerceStudio`（可用 `APP_DATA_DIR` 覆盖），与开发模式的 `backend/data` 隔离。
- 首次启动自动创建数据库、种子数据与演示运行；关闭控制台窗口即退出。
- `scripts/build-exe.ps1` 执行前端构建、PyInstaller 打包和便携 zip 生成；`release/`、`build/`、`*.exe` 被 `.gitignore` 忽略，二进制通过 GitHub Releases 分发。

