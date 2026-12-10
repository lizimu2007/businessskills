// Smoke-check the packaged single-file app (served at APP_URL).
import { chromium } from "playwright";

const APP_URL = process.env.APP_URL || "http://127.0.0.1:8200";
const errors = [];
let browser = null;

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

  await page.goto(`${APP_URL}/`, { waitUntil: "domcontentloaded" });
  await page.getByText("今天，想让 AI 帮你卖什么？").first().waitFor({ timeout: 30000 });
  const text = await page.locator("body").innerText();
  if (!text.includes("新品上市营销")) throw new Error("工作台缺少目标模板");
  console.log("✓ packaged app: workbench rendered with seed data");

  const runs = await fetch(`${APP_URL}/api/runs?limit=1`).then((response) => response.json());
  if (runs.items?.length) {
    await page.goto(`${APP_URL}/runs/${runs.items[0].id}`, { waitUntil: "domcontentloaded" });
    await page.getByText("综合得分").first().waitFor({ timeout: 30000 });
    const detail = await page.locator("body").innerText();
    if (!detail.includes("扣分原因") || !detail.includes("八项指标")) {
      throw new Error("运行详情缺少评分面板");
    }
    console.log(`✓ packaged app: run detail rendered (${runs.items[0].status}, ${runs.items[0].score_total})`);
  }

  await page.goto(`${APP_URL}/agents`, { waitUntil: "domcontentloaded" });
  await page.getByText("把方法论，封装成可复用的智能体").first().waitFor({ timeout: 20000 });
  console.log("✓ packaged app: agents page rendered");

  await page.goto(`${APP_URL}/settings`, { waitUntil: "domcontentloaded" });
  await page.getByText("粘贴 API 接口，立即接入").first().waitFor({ timeout: 20000 });
  if (!(await page.locator("#api-paste").isVisible())) {
    throw new Error("settings quick API paste input missing");
  }
  console.log("✓ packaged app: settings quick API paste input rendered");

  if (errors.length) throw new Error(`浏览器错误：${JSON.stringify(errors.slice(0, 6))}`);
  console.log("PACKAGED APP CHECK PASSED");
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
