# AI Commerce Studio

> 模拟 AI 电商平台：可插拔智能体 · 串行任务编排 · 透明可复算的量化评分。
> **默认用确定性 Mock LLM 完整运行**；可选接入 DeepSeek，失败时显式降级，绝不伪造模型成功。

> **GitHub 仓库**：https://github.com/lizimu2007/businessskills

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.166-009688?style=flat-square&logo=fastapi&logoColor=white" />
  <img alt="React" src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.6-3178C6?style=flat-square&logo=typescript&logoColor=white" />
  <img alt="Tests" src="https://img.shields.io/badge/pytest-25%20passed-3B735C?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-C9502C?style=flat-square" />
</p>

![运行详情：步骤时间线、结构化产物与量化评分](docs/screenshots/02-run-detail.png)

---

## 这是什么

AI Commerce Studio 把一个“AI 电商营销团队”拆成可观测的工程结构：

- **11 个预置智能体**：用户画像、商品卖点、受众分群、个性化推荐、营销文案、优惠与券、活动策划、评论洞察、客服/私域话术、合规审查、质量评审。
- **7 个工作目的**：新品上市、老客召回、清仓促销、详情页优化、直播脚本、私域社群、自由组合。
- **完整可观测性**：步骤时间线、实时日志、结构化产物、输入快照、token/成本/时延、分项指标、扣分证据、公式与权重。
- **可复算评分**：8 项指标加权总分，权重归一化，改权重即可重算；JSON/CSV 导出、两次运行对比。
- **可扩展智能体**：界面创建/编辑/复制/启停/删除/版本化自定义智能体；JSON Schema 校验输入输出；可单独测试，也可加入流水线。
- **诚实的失败路径**：关键步骤失败 = 任务失败；非关键失败 = 显式降级占位并继续；超时、重试、降级、失败全部进入稳定性评分，绝不伪装成功。

> 模拟环境：不接真实支付、不真实下单、不发送真实营销消息。

---

## 快速启动（Windows 免安装应用）

Windows 免安装版内置前端、后端、种子数据与默认配置，**不需要安装 Python、Node.js 或数据库，也不需要 API Key**。

### 方式 A：下载发行版（推荐）

1. 打开 [GitHub Releases](https://github.com/lizimu2007/businessskills/releases/latest)；
2. 下载 `AICommerceStudio-portable.zip`；
3. 解压后双击 `AICommerceStudio.exe`。

如果你拿到的是已经构建好的本地工作区，也可以直接双击 `release\AICommerceStudio.exe`、`启动 AI Commerce Studio.cmd` 或根目录 `AI Commerce Studio.lnk`。

### 方式 B：从源码构建免安装版

```powershell
git clone https://github.com/lizimu2007/businessskills.git
cd businessskills
.\scripts\setup.ps1
.\scripts\build-exe.ps1
```

构建完成后双击 `release\AICommerceStudio.exe`，或双击 `启动 AI Commerce Studio.cmd`。构建脚本会生成 `release\AICommerceStudio.exe` 与 `release\AICommerceStudio-portable.zip`。

> 仓库不提交二进制构建产物（`release/`、`build/`、`*.exe` 均在 `.gitignore` 中）。发行版请从 GitHub Releases 下载，或按上面的命令自行构建。

### 启动后会发生什么

- 首次启动约 2–5 秒，随后自动打开默认浏览器；
- 应用界面：`http://127.0.0.1:8000/`；
- 若 8000 端口被占用，会自动使用 8001/8002…，并在控制台窗口显示实际地址；
- 关闭黑色控制台窗口即退出应用；
- 未做代码签名，Windows SmartScreen 可能提示“未知发布者”，选择“更多信息 → 仍要运行”。

**默认地址：**

| 服务 | 地址 |
| --- | --- |
| 应用界面（内置前端） | http://127.0.0.1:8000/ |
| 后端 API | http://127.0.0.1:8000/api |
| Swagger 文档 | http://127.0.0.1:8000/docs |
| OpenAPI JSON | http://127.0.0.1:8000/api/openapi.json |
| 健康检查 | http://127.0.0.1:8000/api/health |

**数据与配置：**

- 数据库：`%LOCALAPPDATA%\AICommerceStudio\app.db`；
- 日志：`%LOCALAPPDATA%\AICommerceStudio\app.log`；
- 首次启动自动写入 30 用户 / 20 商品 / 11 智能体 / 7 目标 / 1 条演示运行；
- 重置：关闭应用后删除 `%LOCALAPPDATA%\AICommerceStudio\app.db*`，再启动；
- DeepSeek 可选：打开「设置」→「快捷接入」粘贴 API Key，或设置环境变量 `DEEPSEEK_API_KEY` 后启动；默认 Mock 模式无需 Key。

详细打包说明见 [docs/packaged-app.md](docs/packaged-app.md)。

---

## 已实现功能

| 模块 | 能力 |
| --- | --- |
| 用户与商品 | 30 个中文画像、20 个商品、订单/行为/评论摘要；筛选、详情、JSON 导入校验、联系方式脱敏 |
| 智能体 | 11 个预置 Agent；自定义 CRUD、复制、启停、版本快照、Schema/提示词编辑、单测运行、故障注入 |
| 编排 | 串行流水线、前序产物引用、步骤超时/重试、关键/非关键、后台执行、SSE、实时轮询 |
| 产物 | 画像、卖点、分群、推荐、文案、券、活动、评论、话术、合规、质检等结构化卡片视图 + 原始 JSON |
| 评分 | 8 项指标、权重归一化、公式/输入/证据/扣分、步骤评分、重算、等级 |
| 报告 | 运行 JSON 报告、指标 CSV、两次运行对比（雷达叠加、分项差异、步骤时延） |
| 设置 | Mock/DeepSeek 模式、快捷粘贴 API Key、连接测试、模型与温度、Mock 延迟、预算、合规词表、默认权重 |
| 持久化 | SQLite；运行、步骤、产物、日志、指标、评分、Agent、设置刷新/重启后仍在 |

---

## 开发模式启动（可选，仅供源码开发）

> 普通用户请使用上方的双击启动方式，不需要阅读本节，也不需要安装 Python/Node.js。

### 环境要求（开发模式）

- **Python 3.11+**（验证环境：3.11.8）
- **Node.js 18+ / npm 9+**（验证环境：Node 26.14.0、npm 11.21.3）
- 无需 Docker；无需数据库服务；无需 API Key
- 可选：Chrome 或 Edge（仅 `npm run screenshots` / `npm run smoke` 使用）

### 一键启动（Windows）

```powershell
cd ai-commerce-studio
.\scripts\setup.ps1
.\scripts\start-all.ps1
```

如果 PowerShell 阻止脚本执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1
```

或使用 PowerShell 7：

```powershell
pwsh -File .\scripts\start-all.ps1
```

### 一键启动（macOS / Linux）

```bash
cd ai-commerce-studio
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/start-all.sh
```

### 分步启动

**Windows**

```powershell
# 终端 1：后端
.\scripts\start-backend.ps1

# 终端 2：前端
.\scripts\start-frontend.ps1
```

**macOS / Linux**

```bash
# 终端 1
./scripts/start-backend.sh

# 终端 2
./scripts/start-frontend.sh
```

**完全手动**

```bash
# 后端（Windows 把 bin/ 换成 .venv\Scripts\）
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 前端
cd frontend
npm ci
npm run dev
```

### 开发模式地址

| 服务 | 地址 |
| --- | --- |
| 开发前端（Vite HMR） | http://127.0.0.1:5173 |
| 后端 API / 同源页面 | http://127.0.0.1:8000 |
| Swagger 文档 | http://127.0.0.1:8000/docs |
| OpenAPI JSON | http://127.0.0.1:8000/api/openapi.json |
| 健康检查 | http://127.0.0.1:8000/api/health |

> 开发时修改前端代码请访问 5173（带热更新）；8000 同时提供 API 和已构建的静态前端，适合验证生产构建。普通用户直接双击应用即可，无需使用开发模式。

开发模式首次启动会自动建表并写入中文种子数据，并执行一次完整的「新品上市营销」演示（约 1–2 秒），因此历史上立刻有一条可查看的运行。刷新页面或重启服务后数据仍在。

> 开发模式与打包版使用独立数据库：开发库为 `backend/data/app.db`，打包版为 `%LOCALAPPDATA%\AICommerceStudio\app.db`。正常首次启动都会写入 1 条演示运行；仓库截图使用的本地开发库额外保留了自定义智能体与降级/失败示例，删除对应数据库即可重置。

---

## Mock 与 DeepSeek 模式

| | Mock（默认） | DeepSeek（可选） |
| --- | --- | --- |
| 需要 Key | 否 | 是（环境变量或设置页快捷接入） |
| 网络 | 不需要 | 需要可访问 DeepSeek API |
| 生成方式 | 确定性规则/模板，输入不同则结果不同 | 真实模型，`response_format=json_object` |
| 可复现 | 相同输入必得相同结果 | 受模型随机性影响 |
| 成本 | 估算 token 与模拟成本 | 按公开价格估算（非账单） |
| 失败行为 | 不会失败（除非故障注入/超时） | **显式降级到 Mock**，写入 `fallback_reason`，步骤/运行标记 degraded |

**DeepSeek 切换步骤**

方式 A（推荐，界面内完成）：

1. 打开「设置」→「快捷接入」；
2. 粘贴 `sk-...`、`https://api.deepseek.com`、JSON 或多行 env 配置，点击「识别并填入」；
3. 点击「保存并测试」：自动切到 DeepSeek 模式、加密保存 Key 并测试连接；
4. 连接成功后即可在工作台发起真实模型任务。若测试失败，仍可保存但任务会显式降级。

方式 B（环境变量）：

1. 复制 `.env.example` 为 `.env`（项目根目录）；
2. 填入：

```dotenv
DEEPSEEK_API_KEY=sk-...
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

3. 重启后端；
4. 在「设置」页选择 DeepSeek 模式（或直接改 `app_settings` 的 `model_mode`）。

**降级契约（重要）**

- 未配置 Key、网络错误、超时、HTTP 非 200、返回非 JSON、输出未通过 JSON Schema —— 任一情况都会明确降级到 Mock。
- 降级后：`provider=mock`、`fallback=true`、`fallback_reason` 可读；步骤状态为 `degraded`；运行状态为 `degraded`；稳定性评分扣分。
- 永远不会把 Mock 结果标记为 DeepSeek 成功；也永远不会因为“想成功”而跳过 Schema 校验。
- **Key 来源**：环境变量 `DEEPSEEK_API_KEY` 或设置页「快捷接入」。设置页保存的 Key 在 Windows 下使用 DPAPI 按当前用户加密，其他平台使用带标记的本地编码；`GET /api/settings` 只返回掩码与来源，永不返回明文；Key 不会进入运行产物、日志或导出报告。环境变量优先于设置页保存的 Key。

---

## 5–10 分钟演示路径

### 1. 跑通「新品上市营销」

1. 打开应用 http://127.0.0.1:8000/（开发模式为 http://127.0.0.1:5173）；
2. 工作台默认选中「新品上市营销」、用户 `u001 林**`、商品 `p001 微囊咖啡因精华液`、渠道「小红书」、5 条文案；
3. 点击「启动任务并查看过程」；
4. 在运行详情页观察：左侧 7 个步骤依次推进、中间产物切换、右侧评分在结束后生成；
5. 点击步骤可查看时间、tokens、成本、日志、输入快照与原始 JSON。

应看到：总分约 **97.2**（S），目标达成/营销质量/个性化 100，多样性与成本控制有扣分原因；页面明确显示公式和输入值。

### 2. 验证刷新后持久化

刷新运行详情页、重启后端、重新打开历史页，运行、步骤、产物和评分仍然存在（SQLite 持久化）。

### 3. 验证自定义智能体参与任务

1. 进入「智能体管理」→「新建智能体」；
2. 填名称（如「渠道适配体检」），保留默认输出 Schema（`summary/key_points/recommendation/confidence`）；
3. 保存后点击「测试」→「运行测试」，查看结构化输出、Schema 校验、耗时与日志；
4. 复制它的 `key`；
5. 回到工作台 →「添加智能体」→ 选择它 → 启动任务；
6. 运行详情会出现该自定义步骤且成功，产物以卡片展示。

本仓库的 [08-custom-agent-run.png](docs/screenshots/08-custom-agent-run.png) 即该流程的真实截图。

### 4. 验证失败/降级（不白屏、不假装成功）

**非关键降级**

1. 在智能体管理里复制任意 Agent，或新建一个；
2. 编辑 → 运行参数 → 故障注入选「模拟运行时错误」；超时设为 2s、重试 0；
3. 回到工作台，把它加入流水线，并取消勾选「关键步骤」；
4. 启动任务：该步骤显示「降级」，产物是带 `_degraded=true` 的显式占位，后续步骤继续执行；运行状态为「降级完成」，稳定性评分扣分。

**关键失败**

同样的 Agent 勾选「关键步骤」再跑一次：运行状态为「失败」，后续步骤为「未执行」，稳定性大幅下降，页面顶部明确提示「任务失败，未生成完整结果」。

对应截图：[09-degraded-run.png](docs/screenshots/09-degraded-run.png)、[10-failed-run.png](docs/screenshots/10-failed-run.png)。

**超时**：同一 Agent 的故障注入选「模拟超时」，并设置 2s 超时；步骤会因 Future 超时被中止等待，记录「步骤超时（>2s）」。

### 5. 验证权重可复算

1. 运行详情右侧点击「调权重」；
2. 例如把「多样性」拉到 80%，其余自动归一化；
3. 点击「保存并重算」；
4. 总分按新权重变化，原始指标分、证据与扣分原因保持不变；刷新后新总分仍在。

### 6. 验证导出与对比

1. 运行详情右上角导出 `JSON` / `CSV`；
2. JSON 中 `scorecard.total` 与运行总分一致；CSV 的 `weighted` 列求和与总分一致；
3. 进入「任务历史」，勾选两次运行 →「开始对比」；
4. 查看总分差、8 项指标差异、权重变化与步骤时延差异。

### 7. 验证 JSON 导入

「用户与商品」→「导入 JSON」：可先「仅校验」，再导入；非法条目会返回字段级错误，合法条目写入后可在工作台选择。

---

## 评分体系

默认总分（权重可配置并自动归一化）：

```
总分 = 0.20×目标达成 + 0.20×营销质量 + 0.15×个性化 + 0.10×多样性
     + 0.10×合规 + 0.10×效率 + 0.10×稳定性 + 0.05×成本控制
```

| 指标 | 口径 |
| --- | --- |
| 目标达成 | 交付物齐全率 60% + Schema 通过率 40%；降级产物算 0.5 |
| 营销质量 | 卖点覆盖 45% + CTA 完整 30% + 渠道长度适配 25% |
| 个性化 | 偏好类目 35% + 标签 35% + 价格带 15% + 生命周期 15%，必须有文本证据 |
| 多样性 | distinct-2gram 55% + (1−平均两两 Jaccard) 45% |
| 合规 | 100 − 绝对化 8 / 敏感词 15 / 夸大承诺 12 / 价格不一致 20，逐条证据 |
| 效率 | 基于总时延 / 时延预算，超时递减 |
| 稳定性 | 成功率、降级、失败、重试、pending；失败与降级直接扣分 |
| 成本控制 | 估算成本 / 算力预算，超预算递减 |

- 每个分项都返回 **公式、输入值、权重、扣分原因、证据**。
- 步骤级评分：产物完整 40%、运行稳定 25%、步骤时延 20%、模型可信 15%。
- 评分详情与可复算说明见 [docs/architecture.md](docs/architecture.md#6-评分引擎)。

---

## 页面截图

| 工作台 | 运行详情 |
| --- | --- |
| ![工作台](docs/screenshots/01-workbench.png) | ![运行详情](docs/screenshots/02-run-detail.png) |

| 智能体管理 | 用户与商品 |
| --- | --- |
| ![智能体](docs/screenshots/03-agents.png) | ![用户与商品](docs/screenshots/04-catalog.png) |

| 任务历史 | 设置 |
| --- | --- |
| ![历史](docs/screenshots/05-history.png) | ![设置](docs/screenshots/06-settings.png) |

| 两次运行对比 | 自定义 Agent 参与任务 |
| --- | --- |
| ![对比](docs/screenshots/07-compare.png) | ![自定义 Agent](docs/screenshots/08-custom-agent-run.png) |

| 非关键失败 → 降级继续 | 关键失败 → 任务失败 |
| --- | --- |
| ![降级](docs/screenshots/09-degraded-run.png) | ![失败](docs/screenshots/10-failed-run.png) |

截图由 `frontend/scripts/capture.mjs` 使用 Playwright + 本机 Chrome 在真实页面上生成，非静态 Mock。

---

## 测试与构建

### 后端

```bash
cd backend
# Windows
.\.venv\Scripts\python.exe -m pytest -q
# macOS / Linux
.venv/bin/python -m pytest -q
```

实际结果：**25 passed**。

覆盖：

- 智能体注册表、Mock 确定性/输入敏感性、Schema 校验、故障注入、CRUD/复制/版本/预置保护；
- 新品上市 7 步编排、产物、进度、持久化、非关键开关、重复 Agent 唯一 key；
- 8 项指标、权重归一化、改权重重算、多样性真实计算、合规证据与扣分；
- 无 Key 降级、DeepSeek API 失败降级、DeepSeek 非法 Schema 回退、关键失败、非关键降级、步骤超时；
- API 主流程、导出 JSON/CSV 一致性、重算、对比、SSE、重跑、设置、自定义 Agent 加入流水线、导入校验与错误码；
- 快捷 API Key 解析写入、DPAPI/本地加密存储、接口仅返回掩码、清除 Key、无 Key 连接测试返回 400、保存的 Key 确实传入模型提供方。

### 前端

```bash
cd frontend
npm run typecheck
npm run build
```

实际结果：

- `tsc --noEmit` 通过；
- `vite build` 通过：2155 modules，`dist/assets/index-*.js` 约 1.43 MB（gzip 455 KB，体积主要来自 ECharts）。

### 浏览器端验收

```bash
cd frontend
npm run smoke        # 真实浏览器：启动任务 → 改权重重算 → 创建 Agent → 加入流水线 → 成功运行 → 历史页
npm run verify       # 非破坏性交互：详情抽屉、版本记录、Agent 单测、设置保存、历史勾选对比、移动端布局
npm run screenshots  # 生成 docs/screenshots/*.png 并断言页面无控制台错误
npm run check:exe    # 针对打包版 exe（默认 http://127.0.0.1:8000）做真实浏览器验收
```

实际结果：`UI smoke passed`、`UI checks passed`（含快捷 Key 解析 → 加密保存 → 掩码刷新 → 清除）、`PACKAGED APP CHECK PASSED`；10 张截图生成成功，页面无 console/page error。

> 截图/冒烟测试需要本机 Chrome 或 Edge。若都没有，可先 `npx playwright install chromium`（约 130 MB），脚本会自动尝试系统 Chrome/Edge/内置 Chromium。

### 打包 Windows 可执行文件

```powershell
cd ai-commerce-studio
.\scripts\setup.ps1
.\scripts\build-exe.ps1
```

实际结果：PyInstaller 6.22.3 + Python 3.11.8 构建成功，生成 `release\AICommerceStudio.exe`（约 24.5 MB）与 `release\AICommerceStudio-portable.zip`；打包版在真实浏览器中通过工作台、运行详情、Agent 页面验收，DeepSeek 无 Key 时显式降级为 Mock。

### 导出研究报告 PDF

```powershell
.\scripts\export-report.ps1
```

该脚本使用 Python Markdown 生成排版 HTML，再由 Playwright + Chrome 打印 A4 PDF，输出：

- `docs\research-report.pdf`
- 桌面 `AI Commerce Studio 研究报告.pdf`

要求：已安装 backend venv、`frontend/node_modules`，以及 Chrome/Edge；脚本会自动安装 `requirements-docs.txt`。

---

## 目录结构

```text
ai-commerce-studio/
├── AI Commerce Studio.lnk           # 双击启动（本地生成，gitignore）
├── 启动 AI Commerce Studio.cmd       # 双击启动备用入口
├── backend/
│   ├── run_app.py                  # 打包版启动器：选端口/开浏览器/数据目录
│   ├── assets/app.ico              # 应用图标
│   ├── app/
│   │   ├── agents/                 # 统一 Agent 运行时
│   │   │   ├── base.py             # AgentExecution 结果类型 / 日志
│   │   │   ├── builtin.py          # 11 个预置 Agent 的 Schema 与 Prompt
│   │   │   ├── llm.py              # MockLLM / DeepSeek / 显式降级
│   │   │   ├── mock_generators.py  # 确定性规则生成器
│   │   │   ├── prompts.py          # {{ ... }} 路径渲染（支持前序产物）
│   │   │   ├── registry.py         # 注册表 + 统一执行（校验/超时/回退）
│   │   │   └── validation.py       # JSON Schema 校验 / 样板生成 / 降级占位
│   │   ├── api/                    # health/users/products/agents/goals/runs/settings
│   │   ├── orchestrator/
│   │   │   ├── engine.py           # 创建/执行/重试/超时/降级/SSE 事件
│   │   │   └── scoring.py          # 8 项指标、步骤评分、重算
│   │   ├── compliance.py           # 合规/价格规则扫描器
│   │   ├── config.py               # 环境变量 / 开发与打包数据目录
│   │   ├── database.py             # SQLAlchemy / SQLite
│   │   ├── main.py                 # FastAPI 入口、内嵌前端、SPA 回退、启动种子
│   │   ├── models.py               # 领域模型
│   │   ├── schemas.py              # Pydantic 请求/响应契约
│   │   ├── seed.py                 # 30 用户/20 商品/11 Agent/7 目标/演示运行
│   │   ├── settings_store.py       # 持久化设置与默认值
│   │   ├── secret_store.py         # API Key DPAPI/本地加密与掩码
│   │   └── text_utils.py           # 2-gram / Jaccard / 哈希等
│   ├── data/.gitkeep               # 开发模式 SQLite 目录（数据库被 .gitignore）
│   ├── tests/                      # pytest：agents/orchestration/scoring/fallback/api
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── requirements.lock           # 运行时 pip freeze 锁定
│   └── requirements-build.txt      # PyInstaller 构建依赖
├── frontend/
│   ├── src/
│   │   ├── api/client.ts           # 类型化 API 客户端 + 错误解析
│   │   ├── components/             # Layout / EChart / ScorePanel / ArtifactView / 编辑器等
│   │   ├── lib/                    # meta context + 格式化/权重工具
│   │   ├── pages/                  # Workbench/RunDetail/Agents/Catalog/History/Compare/Settings
│   │   ├── App.tsx / main.tsx / types.ts / index.css
│   ├── scripts/
│   │   ├── capture.mjs             # Playwright 截图 + 页面断言
│   │   ├── ui-smoke.mjs            # 端到端：启动/重算/建 Agent/编排
│   │   ├── ui-checks.mjs           # 抽屉/版本/单测/设置/对比/移动端
│   │   ├── check-packaged.mjs      # 打包版 exe 的真实浏览器验收
│   │   └── print-report-pdf.mjs    # 研究报告 HTML → A4 PDF
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tailwind.config.js / postcss.config.js
│   ├── tsconfig.json / vite.config.ts
│   └── .env.example
├── docs/
│   ├── research-report.md          # 研究背景、设计、使用方式、实验结果
│   ├── research-report.pdf         # 排版后的 PDF 报告
│   ├── architecture.md             # 架构、状态机、公式、扩展点
│   ├── api.md                      # 请求/响应示例、错误码
│   ├── packaged-app.md             # 免安装版启动/数据/重置/打包说明
│   └── screenshots/                # 10 张真实界面截图
├── scripts/
│   ├── setup.ps1 / setup.sh
│   ├── start-backend.ps1 / .sh
│   ├── start-frontend.ps1 / .sh
│   ├── start-all.ps1 / .sh
│   ├── start-app.ps1               # 启动打包版
│   ├── build-exe.ps1               # 构建 exe + 便携 zip
│   ├── build_report_html.py        # Markdown → 排版 HTML
│   └── export-report.ps1           # HTML → PDF 并复制到桌面
├── release/                        # 本地构建产物（gitignore）
│   ├── AICommerceStudio.exe
│   ├── AICommerceStudio-portable.zip
│   └── README.txt                  # 打包版使用说明
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
└── requirements-docs.txt           # 研究报告 PDF 导出依赖
```

---

## API

完整请求/响应示例与错误码见 [docs/api.md](docs/api.md)。核心端点：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查、模型模式、种子数据计数 |
| GET/POST | `/api/users` | 用户列表/创建；支持筛选 |
| GET/PUT/DELETE | `/api/users/{id}` | 用户详情/更新/删除 |
| POST | `/api/users/import` | JSON 批量导入（校验、脱敏、`dry_run`） |
| GET/POST | `/api/products` | 商品列表/创建 |
| GET/PUT/DELETE | `/api/products/{id}` | 商品详情/更新/删除 |
| POST | `/api/products/import` | 商品 JSON 导入 |
| GET/POST | `/api/agents` | Agent 列表/创建自定义 |
| GET/PUT/PATCH/DELETE | `/api/agents/{id}` | 详情/更新（版本+1）/启停/删除 |
| POST | `/api/agents/{id}/test` | 单独测试运行 |
| POST | `/api/agents/{id}/clone` | 复制 |
| GET | `/api/agents/{id}/versions` | 版本快照 |
| GET/POST | `/api/goals` | 目标模板/自定义目标 |
| GET/PUT/DELETE | `/api/goals/{id}` | 目标详情/更新/删除 |
| GET/POST | `/api/runs` | 历史/创建（`?execute=sync` 用于测试） |
| GET | `/api/runs/{id}` | 运行详情 + 步骤 + 分数 |
| GET | `/api/runs/{id}/steps` | 步骤 + 步骤评分 |
| GET | `/api/runs/{id}/events` | SSE 实时事件流 |
| GET | `/api/runs/{id}/score` | 分项指标 + 总分 |
| POST/PUT | `/api/runs/{id}/score/recompute` | 改权重重算 |
| GET | `/api/runs/{id}/export?format=json\|csv` | 导出 |
| POST | `/api/runs/{id}/rerun` | 重跑 |
| GET | `/api/runs/compare?base_id=&target_id=` | 两次运行对比 |
| GET/PUT | `/api/settings` | 设置（Key 只返回掩码，永不返回明文） |
| POST | `/api/settings/test-deepseek` | 测试 API Key / Base URL 连接（不保存） |

错误约定：`400` 业务校验、`403` 预置资源保护、`404` 不存在、`409` 评分未就绪、`422` Pydantic 校验。

---

## 数据、隐私与持久化

- SQLite 默认路径：`backend/data/app.db`（可通过 `DATABASE_URL` 覆盖）。
- 首次启动：自动建表 + 幂等写入种子数据 + 一次演示运行。
- 姓名入库即脱敏为 `林**`；手机号/邮箱只存脱敏串；Agent 输入快照只含脱敏字段。
- 删除数据库即可重置：

```bash
rm backend/data/app.db*          # macOS / Linux
Remove-Item backend\data\app.db* -Force   # Windows
```

也可设置 `RESET_DB_ON_START=true` 后重启（危险，仅本地）。
- 无登录鉴权，适合本地演示；不要把实例直接暴露到公网。

---

## 配置项

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | 见说明 | 开发模式 `backend/data/app.db`；打包版 `%LOCALAPPDATA%\AICommerceStudio\app.db` |
| `APP_DATA_DIR` | 见说明 | 打包版数据目录；开发模式默认 `backend/data` |
| `APP_PORT` | `8000` | 打包版首选端口，占用时自动递增 |
| `FRONTEND_DIST` | 自动探测 | 内嵌前端目录；开发/自定义部署时可覆盖 |
| `DEEPSEEK_API_KEY` | 空 | 为空时使用设置页 Key 或 Mock；环境变量优先，仅服务端读取 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容地址 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型名 |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | 允许的前端来源 |
| `MOCK_LATENCY_MS` | `260` | 单步 Mock 延迟，便于观察时间线 |
| `SEED_DEMO_RUN` | `true` | 首次启动是否执行演示任务 |
| `RESET_DB_ON_START` | `false` | 启动时清库（危险） |
| `VITE_API_BASE` | `/api` | 前端 API 前缀（Vite 代理到 8000） |

设置页可在线调整模型模式、API Key、温度、Mock 延迟、预算、合规词表与默认权重；这些值存 SQLite，不需要重启（环境变量 Key 仍需重启生效）。

---

## 上传到 GitHub

仓库已包含 `README.md`、`LICENSE`、`.gitignore`、`.env.example`、依赖锁定文件、测试、启动脚本与文档，可直接上传。

### 方式 A：命令行（推荐）

```bash
cd ai-commerce-studio
git init
git add .
git commit -m "feat: AI Commerce Studio - simulated AI commerce platform"
git branch -M main
git remote add origin https://github.com/<your-name>/ai-commerce-studio.git
git push -u origin main
```

先在 GitHub 创建空仓库（不要勾选自动生成 README / .gitignore），再执行上面的 `remote add` 与 `push`。

提交前确认：

```bash
git status
```

不应出现 `.env`、`backend/data/*.db`、`node_modules/`、`.venv/`、`dist/`（`.gitignore` 已覆盖）。

### 方式 B：网页上传

1. GitHub → New repository → 命名 `ai-commerce-studio`；
2. 在本地删除 `.env`、`.venv`、`node_modules`、`backend/data/*.db`、`frontend/dist`（或确保不选）；
3. 将整个目录拖拽到 GitHub 上传页，或使用 GitHub Desktop；
4. 提交后确认 README 图片路径为 `docs/screenshots/...`。

> 仓库已通过 GitHub Desktop 自带 Git 推送到 `lizimu2007/businessskills`。本机未把系统级 `git` 加入 PATH，但 GitHub Desktop 内置 Git 与凭据可正常完成提交/推送；安装 Git 后仍可使用标准命令更新。

---

## 已知限制

- **单机架构**：SQLite + 线程执行，不支持多实例、分布式队列、断点续跑、任务取消。
- **无鉴权/多租户**：仅适合本地演示，不要暴露公网。
- **API Key 存储边界**：Windows 下使用当前用户 DPAPI 加密；非 Windows 使用带标记的 base64 本地编码（仅用于本地演示）。拥有本机账户访问权限的人仍可能使用该 Key；公网部署应改用密钥管理服务并增加鉴权。
- **SSE 为数据库轮询实现**：不是事件总线；生产可替换 Redis/Kafka。
- **Token/成本是估算**：Mock 按文本长度估算，DeepSeek 按公开价格与 usage 估算，不是真实账单。
- **Mock 文本质量有限**：确定性模板保证可复现与结构合法，但不代表真实营销效果；高质量文本需 DeepSeek。
- **自定义 Agent 的 Mock 由输出 Schema 驱动**：结构合法、输入相关，但内容深度有限。
- **无 Alembic 迁移**：使用 `create_all`；升级模型需手动迁移或重建数据库。
- **故障注入是测试能力**：`simulate_failure` 属于模拟环境功能，生产环境应关闭/移除。
- **前端包体较大**：ECharts 全量引入导致 JS 约 1.43 MB（gzip 455 KB）；可按需引入优化。
- **截图依赖系统 Chrome/Edge**：`npm run screenshots` / `npm run smoke` 需要浏览器；应用本身运行不需要。
- **打包版仅 Windows x64**：未做代码签名，首次运行 SmartScreen 可能提示未知发布者；PyInstaller 单文件首次启动需 2–5 秒解压，杀毒软件偶发误报。
- **打包产物不提交 Git**：`release/`、`build/`、`*.exe`、`*.lnk` 已忽略；GitHub 仓库需自行运行 `scripts\build-exe.ps1`，或把 exe/zip 上传到 GitHub Releases。
- **Python 版本**：验证于 3.11.8；3.12/3.13 理论兼容，未在 3.14 alpha 上验证。
- **本机验证边界**：开发机为 Windows，与脚本等价的启动命令已实际跑通，PowerShell 脚本已通过语法检查；本机没有 bash，`*.sh` 只做人工/语法审阅。GitHub 推送已通过 GitHub Desktop 内置 Git 完成，但系统级 `git` 未加入 PATH。

---

## 文档

- [研究报告](docs/research-report.md)：研究背景、研究问题、系统设计、使用方式、实验结果与讨论。
- [研究报告 PDF](docs/research-report.pdf)：排版后的 A4 PDF 版本。
- [架构设计](docs/architecture.md)：数据模型、状态机、降级契约、评分公式、扩展点。
- [API 参考](docs/api.md)：请求/响应示例、SSE 格式、错误码。
- [免安装版说明](docs/packaged-app.md)：双击启动、数据目录、重置、DeepSeek 与打包说明。
- [界面截图](docs/screenshots/)：真实浏览器截图。

## License

[MIT](LICENSE) © 2026 AI Commerce Studio contributors
