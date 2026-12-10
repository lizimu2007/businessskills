// Capture real interface screenshots and perform a light end-to-end smoke check.
// Usage: npm run dev + backend running, then: npm run screenshots
import { chromium } from "playwright";
import fs from "node:fs/promises";
import path from "node:path";

const APP_URL = process.env.APP_URL || "http://127.0.0.1:5173";
const API_URL = process.env.API_URL || "http://127.0.0.1:8000/api";
const OUT_DIR = path.resolve(process.cwd(), "..", "docs", "screenshots");

const consoleErrors = [];
const pageErrors = [];
let browser = null;

async function api(pathname, options = {}) {
  const response = await fetch(`${API_URL}${pathname}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (!response.ok) {
    throw new Error(`API ${pathname} -> ${response.status}: ${await response.text()}`);
  }
  return response.json();
}

async function ensureCustomAgent() {
  const agents = await api("/agents");
  const existing = agents.find((agent) => agent.name === "渠道适配体检（演示）");
  if (existing) return existing;
  return api("/agents", {
    method: "POST",
    body: JSON.stringify({
      name: "渠道适配体检（演示）",
      description: "界面截图与端到端验收使用的自定义智能体：检查渠道适配并给出分数。",
      category: "自定义",
      input_schema: {
        type: "object",
        properties: { user: { type: "object" }, product: { type: "object" }, channel: { type: "string" } },
        required: ["user", "product"],
      },
      output_schema: {
        type: "object",
        required: ["summary", "channel_score", "tips"],
        properties: {
          summary: { type: "string" },
          channel_score: { type: "integer", minimum: 0, maximum: 100 },
          tips: { type: "array", items: { type: "string" } },
        },
      },
      prompt_template: "请检查 {{ channel }} 渠道的文案适配：{{ json:product }} / {{ json:user }}",
      system_prompt: "你是电商渠道审核专家，只输出 JSON。",
      timeout_seconds: 8,
      max_retries: 1,
      tools: ["channel_specs"],
      simulate_failure: "none",
    }),
  });
}

async function ensureFailureAgent() {
  const agents = await api("/agents");
  const existing = agents.find((agent) => agent.name === "故障注入演示（非关键）");
  if (existing) {
    return api(`/agents/${existing.id}`, {
      method: "PUT",
      body: JSON.stringify({ simulate_failure: "error", enabled: true }),
    });
  }
  return api("/agents", {
    method: "POST",
    body: JSON.stringify({
      name: "故障注入演示（非关键）",
      description: "刻意注入运行时错误，用于验证非关键步骤降级、日志与稳定性评分。",
      category: "演示",
      output_schema: {
        type: "object",
        required: ["summary"],
        properties: { summary: { type: "string" } },
      },
      prompt_template: "输出 JSON：{{ input }}",
      system_prompt: "只输出 JSON。",
      timeout_seconds: 3,
      max_retries: 0,
      simulate_failure: "error",
    }),
  });
}

async function createRun(payload) {
  return api("/runs?execute=sync", { method: "POST", body: JSON.stringify(payload) });
}

async function main() {
  await fs.mkdir(OUT_DIR, { recursive: true });

  const health = await api("/health");
  if (health.counts.users < 30 || health.counts.products < 20) {
    throw new Error("种子数据不完整，请先启动后端完成初始化");
  }

  // Make sure we have at least two successful runs for the comparison page.
  let runs = await api("/runs?limit=100");
  let successful = runs.items.filter((run) => run.status === "success");
  const demoRun = successful[0] || runs.items[0];
  if (!demoRun) throw new Error("没有可用的演示运行");

  const customAgent = await ensureCustomAgent();
  const customRun = await createRun({
    goal_key: "free_form",
    user_id: "u003",
    product_id: "p007",
    channel: "抖音",
    tone: "专业理性",
    budget: 3200,
    compute_budget: 0.05,
    copies_count: 4,
    pipeline: [
      { agent_key: "user_portrait", critical: true },
      { agent_key: customAgent.key, critical: true },
      { agent_key: "marketing_copy", critical: true },
      { agent_key: "compliance_check", critical: true },
      { agent_key: "quality_review", critical: true },
    ],
  });
  if (customRun.status !== "success") {
    throw new Error(`自定义智能体流水线未成功：${customRun.status} ${customRun.error_message}`);
  }

  const failureAgent = await ensureFailureAgent();
  const degradedRun = await createRun({
    goal_key: "free_form",
    user_id: "u001",
    product_id: "p001",
    channel: "小红书",
    tone: "真诚种草",
    budget: 5000,
    compute_budget: 0.05,
    copies_count: 4,
    pipeline: [
      { agent_key: "user_portrait", critical: true },
      { agent_key: "marketing_copy", critical: true },
      { agent_key: failureAgent.key, critical: false, timeout_seconds: 2 },
      { agent_key: "compliance_check", critical: true },
      { agent_key: "quality_review", critical: true },
    ],
  });
  if (degradedRun.status !== "degraded") {
    throw new Error(`降级演示状态异常：${degradedRun.status} ${degradedRun.error_message}`);
  }

  const failedRun = await createRun({
    goal_key: "free_form",
    user_id: "u001",
    product_id: "p001",
    channel: "小红书",
    tone: "真诚种草",
    budget: 5000,
    compute_budget: 0.05,
    copies_count: 3,
    pipeline: [
      { agent_key: "user_portrait", critical: true },
      { agent_key: "marketing_copy", critical: true },
      { agent_key: failureAgent.key, critical: true, timeout_seconds: 2 },
      { agent_key: "quality_review", critical: true },
    ],
  });
  if (failedRun.status !== "failed") {
    throw new Error(`关键失败演示状态异常：${failedRun.status} ${failedRun.error_message}`);
  }

  browser = await chromium
    .launch({ channel: "chrome" })
    .catch(() => chromium.launch({ channel: "msedge" }))
    .catch(() => chromium.launch());
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    deviceScaleFactor: 1,
    locale: "zh-CN",
    timezoneId: "Asia/Shanghai",
  });
  const page = await context.newPage();
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });
  page.on("pageerror", (error) => pageErrors.push(error.message));

  async function capture(name, url, { fullPage = false, wait = 1500, anchor, click } = {}) {
    await page.goto(`${APP_URL}${url}`, { waitUntil: "domcontentloaded" });
    if (anchor) await page.getByText(anchor, { exact: false }).first().waitFor({ timeout: 15000 });
    if (click) {
      await page.getByRole("button", { name: new RegExp(click) }).first().click();
      await page.waitForTimeout(500);
    }
    await page.waitForTimeout(wait);
    await page.screenshot({ path: path.join(OUT_DIR, name), fullPage });
    console.log(`captured ${name}`);
  }

  await capture("01-workbench.png", "/", { anchor: "今天，想让 AI 帮你卖什么？", fullPage: true });
  await capture("02-run-detail.png", `/runs/${demoRun.id}`, { anchor: "综合得分", fullPage: true, wait: 2200 });
  await capture("03-agents.png", "/agents", { anchor: "把方法论，封装成可复用的智能体", fullPage: true });
  await capture("04-catalog.png", "/catalog", { anchor: "种子数据与 JSON 接入", fullPage: true });
  await capture("05-history.png", "/history", { anchor: "每一次运行，都可追溯与对比", fullPage: true });
  await capture("06-settings.png", "/settings", { anchor: "模型、预算与评分口径", fullPage: true });
  await capture("07-compare.png", `/compare?base=${demoRun.id}&target=${customRun.id}`, {
    anchor: "同一个公式，两次不同的选择",
    fullPage: true,
    wait: 2000,
  });
  await capture("08-custom-agent-run.png", `/runs/${customRun.id}`, {
    anchor: "综合得分",
    click: "渠道适配体检",
    fullPage: true,
    wait: 2000,
  });
  await capture("09-degraded-run.png", `/runs/${degradedRun.id}`, {
    anchor: "任务降级完成",
    click: "故障注入演示",
    fullPage: true,
    wait: 2000,
  });
  await capture("10-failed-run.png", `/runs/${failedRun.id}`, {
    anchor: "任务失败，未生成完整结果",
    fullPage: true,
    wait: 2000,
  });

  // Light E2E assertions: key content must be present, no blank page.
  await page.goto(`${APP_URL}/runs/${demoRun.id}`, { waitUntil: "domcontentloaded" });
  await page.getByText("综合得分", { exact: false }).first().waitFor();
  const bodyText = await page.locator("body").innerText();
  if (!bodyText.includes("扣分原因") || !bodyText.includes("八项指标")) {
    throw new Error("运行详情页缺少评分面板内容");
  }

  await browser.close();

  if (pageErrors.length || consoleErrors.length) {
    throw new Error(`浏览器错误：pageErrors=${JSON.stringify(pageErrors)} consoleErrors=${JSON.stringify(consoleErrors.slice(0, 5))}`);
  }

  console.log(`\nScreenshots written to ${OUT_DIR}`);
  console.log(`Proof run: ${demoRun.id} · custom-agent run: ${customRun.id} · degraded run: ${degradedRun.id} · failed run: ${failedRun.id}`);
}

main().catch(async (error) => {
  console.error(error);
  if (browser) await browser.close().catch(() => undefined);
  process.exitCode = 1;
});
