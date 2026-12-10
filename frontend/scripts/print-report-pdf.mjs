// Print the generated report HTML to a print-quality A4 PDF.
// Usage: node scripts/print-report-pdf.mjs <input.html> <output.pdf>
import { chromium } from "playwright";
import path from "node:path";
import { pathToFileURL } from "node:url";

const input = process.argv[2];
const output = process.argv[3];
if (!input || !output) {
  console.error("Usage: node scripts/print-report-pdf.mjs <input.html> <output.pdf>");
  process.exit(2);
}

const browser = await chromium
  .launch({ channel: "chrome" })
  .catch(() => chromium.launch({ channel: "msedge" }))
  .catch(() => chromium.launch());

try {
  const page = await browser.newPage({ viewport: { width: 1240, height: 1754 }, locale: "zh-CN" });
  page.on("console", (message) => {
    if (message.type() === "error") console.error("BROWSER:", message.text());
  });
  page.on("pageerror", (error) => console.error("PAGEERROR:", error.message));
  await page.goto(pathToFileURL(path.resolve(input)).href, { waitUntil: "networkidle", timeout: 90000 });
  await page.waitForFunction(() => Array.from(document.images).every((img) => img.complete), null, { timeout: 30000 });
  await page.waitForFunction(() => window.__mermaidDone === true, null, { timeout: 60000 });
  const mermaidError = await page.evaluate(() => window.__mermaidError || "");
  if (mermaidError) console.error("MERMAID:", mermaidError);
  await page.waitForTimeout(500);

  const headerTemplate = `
    <div style="font-family: 'Microsoft YaHei', sans-serif; font-size: 7.5px; color: #8a8f98; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between;">
      <span>AI Commerce Studio · 研究与实现报告</span>
      <span>2026-12-10</span>
    </div>`;
  const footerTemplate = `
    <div style="font-family: 'Microsoft YaHei', sans-serif; font-size: 7.5px; color: #8a8f98; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between;">
      <span>github.com/lizimu2007/businessskills</span>
      <span><span class="pageNumber"></span> / <span class="totalPages"></span></span>
    </div>`;

  await page.pdf({
    path: output,
    format: "A4",
    printBackground: true,
    margin: { top: "15mm", right: "15mm", bottom: "17mm", left: "15mm" },
    displayHeaderFooter: true,
    headerTemplate,
    footerTemplate,
    preferCSSPageSize: false,
    tagged: true,
  });
  const stats = await page.evaluate(() => ({
    title: document.title,
    h2: document.querySelectorAll("main.content h2").length,
    images: document.querySelectorAll("img").length,
    mermaid: document.querySelectorAll(".mermaid svg").length,
    github: document.body.innerText.includes("github.com/lizimu2007/businessskills"),
  }));
  console.log(JSON.stringify(stats));
  console.log(`PDF written: ${path.resolve(output)}`);
} finally {
  await browser.close();
}
