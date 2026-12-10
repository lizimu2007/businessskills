// Additional browser checks for non-destructive interactions:
// catalog drawer, agent version/test modals, settings save, history selection → compare.
import { chromium } from "playwright";

const APP_URL = process.env.APP_URL || "http://127.0.0.1:5173";
const errors = [];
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
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));

  // Catalog detail drawer
  await page.goto(`${APP_URL}/catalog`, { waitUntil: "domcontentloaded" });
  await page.getByText("种子数据与 JSON 接入").first().waitFor();
  await page.locator("table tbody tr").first().click();
  await page.getByText("用户画像详情").first().waitFor();
  const drawerText = await page.locator("body").innerText();
  assert(drawerText.includes("手机号") && drawerText.includes("****"), "用户详情未显示脱敏联系方式");
  await page.getByRole("button", { name: "关闭" }).last().click();
  console.log("✓ catalog drawer shows masked profile details");

  // Agent versions + test run
  await page.goto(`${APP_URL}/agents`, { waitUntil: "domcontentloaded" });
  await page.getByText("把方法论，封装成可复用的智能体").first().waitFor();
  await page.getByRole("button", { name: /版本/ }).first().click();
  await page.getByText("版本记录", { exact: false }).first().waitFor();
  assert((await page.locator("body").innerText()).includes("v1"), "版本记录缺少版本号");
  await page.getByRole("button", { name: "关闭" }).last().click();
  await page.getByRole("button", { name: /测试/ }).first().click();
  await page.getByText("测试运行", { exact: false }).first().waitFor();
  await page.getByRole("button", { name: "运行测试" }).click();
  await page.getByText("结构化输出", { exact: false }).first().waitFor({ timeout: 20000 });
  assert((await page.locator("body").innerText()).includes("tokens"), "测试结果缺少 token 统计");
  await page.getByRole("button", { name: "关闭" }).last().click();
  console.log("✓ agent versions and standalone test run work");

  // Settings save (idempotent)
  await page.goto(`${APP_URL}/settings`, { waitUntil: "domcontentloaded" });
  await page.getByText("模型、预算与评分口径").first().waitFor();
  await page.getByRole("button", { name: /^保存设置$/ }).click();
  await page.getByText("设置已保存，新的任务将使用最新配置").first().waitFor({ timeout: 15000 });
  console.log("✓ settings save persists and toasts");

  // Quick API paste → encrypted save → masked display → clear
  const demoKey = "sk-demo-1234567890";
  await page.locator("#api-paste").fill(
    JSON.stringify({
      api_key: demoKey,
      base_url: "https://api.deepseek.com/v1/chat/completions",
      model: "deepseek-chat",
    }),
  );
  await page.getByRole("button", { name: "识别并填入" }).click();
  assert((await page.locator("#api-key-input").inputValue()) === demoKey, "快捷粘贴未填入 API Key");
  assert((await page.locator("#ds-url").inputValue()) === "https://api.deepseek.com", "Base URL 未归一化");
  await page.getByRole("button", { name: /^保存设置$/ }).click();
  await page.getByText("****7890", { exact: false }).first().waitFor({ timeout: 15000 });
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.getByText("****7890", { exact: false }).first().waitFor({ timeout: 15000 });
  const afterReload = await page.locator("body").innerText();
  assert(afterReload.includes("已配置") && !afterReload.includes(demoKey), "API Key 应只显示掩码");
  await page.getByRole("button", { name: /清除已保存 Key/ }).click();
  await page.getByText("已清除本机保存的 API Key").first().waitFor({ timeout: 15000 });
  assert((await page.locator("body").innerText()).includes("尚未配置 API Key"), "清除后应显示未配置");
  console.log("✓ quick paste API key: parse → encrypted save → masked reload → clear");

  // History → compare
  await page.goto(`${APP_URL}/history`, { waitUntil: "domcontentloaded" });
  await page.getByText("每一次运行，都可追溯与对比").first().waitFor();
  await page.locator("table tbody tr").first().waitFor({ timeout: 15000 });
  const checkboxes = page.locator("table tbody input[type=checkbox]");
  const count = await checkboxes.count();
  assert(count >= 2, "任务历史少于 2 条运行，无法对比");
  await checkboxes.nth(0).check();
  await checkboxes.nth(1).check();
  await page.getByRole("button", { name: "开始对比" }).click();
  await page.waitForURL(/\/compare\?base=/, { timeout: 15000 });
  await page.getByText("同一个公式，两次不同的选择").first().waitFor();
  const compareText = await page.locator("body").innerText();
  assert(compareText.includes("分项差异") && compareText.includes("步骤时延"), "对比页缺少分项/时延内容");
  console.log("✓ history selection → comparison page");

  // Mobile responsiveness (no horizontal overflow, nav drawer works)
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, locale: "zh-CN" });
  mobile.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  mobile.on("pageerror", (error) => errors.push(error.message));
  await mobile.goto(APP_URL, { waitUntil: "domcontentloaded" });
  await mobile.getByText("今天，想让 AI 帮你卖什么？").first().waitFor();
  const homeOverflow = await mobile.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  assert(homeOverflow <= 2, `移动端工作台出现横向溢出：${homeOverflow}px`);
  await mobile.getByRole("button", { name: "打开菜单" }).click();
  await mobile.locator("aside").last().getByText("智能体管理").first().waitFor();
  await mobile.getByRole("button", { name: "关闭菜单" }).click();
  const runs = await fetch("http://127.0.0.1:8000/api/runs?limit=1").then((response) => response.json());
  if (runs.items?.[0]) {
    await mobile.goto(`${APP_URL}/runs/${runs.items[0].id}`, { waitUntil: "domcontentloaded" });
    await mobile.getByText("执行时间线").first().waitFor();
    const detailOverflow = await mobile.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert(detailOverflow <= 2, `移动端运行详情出现横向溢出：${detailOverflow}px`);
  }
  await mobile.close();
  console.log("✓ mobile navigation and layouts have no horizontal overflow");

  if (errors.length) throw new Error(`浏览器错误：${JSON.stringify(errors.slice(0, 8))}`);
  console.log("UI checks passed");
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
