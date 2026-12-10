// Browser-level smoke test: start a run, recompute weights, create a custom agent,
// add it to a pipeline through the UI, and verify the run reaches success.
// Requires backend :8000 and frontend :5173 to be running.
import { chromium } from "playwright";

const APP_URL = process.env.APP_URL || "http://127.0.0.1:5173";
const consoleErrors = [];
const pageErrors = [];
let browser = null;

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function main() {
  browser = await chromium
    .launch({ channel: "chrome" })
    .catch(() => chromium.launch({ channel: "msedge" }))
    .catch(() => chromium.launch());
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: "zh-CN" });
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });
  page.on("pageerror", (error) => pageErrors.push(error.message));

  // 1. Workbench → start a real task
  await page.goto(APP_URL, { waitUntil: "domcontentloaded" });
  await page.getByText("今天，想让 AI 帮你卖什么？").first().waitFor({ timeout: 15000 });
  await page.getByRole("button", { name: /启动任务并查看过程/ }).click();
  await page.waitForURL(/\/runs\/run_/, { timeout: 15000 });
  await page.getByText("综合得分").first().waitFor({ timeout: 20000 });
  await page.getByText("已结束", { exact: false }).first().waitFor({ timeout: 30000 });
  const runBody = await page.locator("body").innerText();
  assert(runBody.includes("扣分原因"), "运行详情缺少扣分原因");
  assert(runBody.includes("八项指标"), "运行详情缺少雷达图区域");
  console.log("✓ workbench → run detail, run finished with score");

  // 2. Recompute with the weight editor
  await page.getByRole("button", { name: /调权重/ }).first().click();
  await page.getByRole("dialog").waitFor();
  await page.getByRole("button", { name: /保存并重算/ }).click();
  await page.getByText("权重已更新，总分已按新公式重算").first().waitFor({ timeout: 15000 });
  console.log("✓ weight editor → recompute persisted");

  // 3. Create a custom agent via the UI
  const suffix = String(Date.now()).slice(-5);
  const agentName = `UI 冒烟智能体 ${suffix}`;
  await page.goto(`${APP_URL}/agents`, { waitUntil: "domcontentloaded" });
  await page.getByRole("button", { name: /新建智能体/ }).first().click();
  await page.getByRole("dialog").waitFor();
  await page.locator("#agent-name").fill(agentName);
  await page.locator("#agent-desc").fill("浏览器端到端验收创建的自定义智能体。");
  await page.getByRole("button", { name: /^创建智能体$/ }).click();
  await page.getByText("已创建", { exact: false }).first().waitFor({ timeout: 20000 });
  await page.getByText(agentName, { exact: false }).first().waitFor({ timeout: 15000 });
  console.log("✓ agents page → custom agent created");

  // 4. Add it to a pipeline and run
  await page.goto(APP_URL, { waitUntil: "domcontentloaded" });
  await page.getByText("今天，想让 AI 帮你卖什么？").first().waitFor({ timeout: 15000 });
  await page.getByRole("button", { name: /添加智能体/ }).first().click();
  await page.getByRole("dialog").waitFor();
  await page.getByPlaceholder("搜索智能体名称、分类…").fill(agentName);
  await page.getByRole("button", { name: new RegExp(agentName) }).first().click();
  await page.getByText(agentName, { exact: false }).first().waitFor({ timeout: 10000 });
  await page.getByRole("button", { name: /启动任务并查看过程/ }).click();
  await page.waitForURL(/\/runs\/run_/, { timeout: 15000 });
  await page.getByText("综合得分").first().waitFor({ timeout: 20000 });
  await page.getByText("已结束", { exact: false }).first().waitFor({ timeout: 40000 });
  const customRunBody = await page.locator("body").innerText();
  assert(customRunBody.includes(agentName), "自定义智能体未出现在运行时间线中");
  assert(customRunBody.includes("成功"), "包含自定义智能体的运行未成功");
  console.log("✓ workbench → custom agent joined pipeline and succeeded");

  // 5. History page renders the new runs
  await page.goto(`${APP_URL}/history`, { waitUntil: "domcontentloaded" });
  await page.getByText("每一次运行，都可追溯与对比").first().waitFor();
  const historyText = await page.locator("body").innerText();
  assert(historyText.includes("成功"), "任务历史未显示成功运行");

  if (pageErrors.length || consoleErrors.length) {
    throw new Error(`浏览器错误：${JSON.stringify({ pageErrors, consoleErrors: consoleErrors.slice(0, 8) })}`);
  }
  console.log("✓ history page rendered, no browser console/page errors");
  console.log("UI smoke passed");
}

main()
  .catch(async (error) => {
    console.error(error);
    if (browser) await browser.close().catch(() => undefined);
    process.exitCode = 1;
  })
  .finally(async () => {
    if (browser) await browser.close().catch(() => undefined);
  });
