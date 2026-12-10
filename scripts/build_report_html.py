#!/usr/bin/env python3
"""Build a print-ready HTML version of docs/research-report.md.

The HTML is intentionally self-contained except for the Mermaid CDN script;
images are resolved relative to the Markdown file. A4 print CSS is included so
Chrome/Playwright can export a clean PDF.
"""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import markdown

ACCENT = "#b45309"
INK = "#1f2933"
MUTED = "#66707f"


def extract_header(raw: str) -> tuple[str, str, str, str]:
    """Return (title, subtitle, github, body_markdown)."""
    if "\n---\n" not in raw:
        return "研究报告", "", "https://github.com/lizimu2007/businessskills", raw
    header, body = raw.split("\n---\n", 1)
    title = "研究报告"
    subtitle = ""
    github = "https://github.com/lizimu2007/businessskills"
    for line in header.splitlines():
        line = line.strip()
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("**——"):
            subtitle = re.sub(r"^\*\*|\*\*$", "", line).strip()
        match = re.search(r"https://github\.com/[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+", line)
        if match:
            github = match.group(0)
    return title, subtitle, github, body


def mermaid_blocks(rendered: str) -> str:
    pattern = re.compile(
        r'<pre><code class="language-mermaid">(.*?)</code></pre>',
        flags=re.DOTALL,
    )

    def replace(match: re.Match[str]) -> str:
        code = html.unescape(match.group(1))
        return f'<div class="mermaid">{code}</div>'

    return pattern.sub(replace, rendered)


def build(md_path: Path, out_path: Path) -> None:
    raw = md_path.read_text(encoding="utf-8")
    title, subtitle, github, body_md = extract_header(raw)
    rendered = markdown.markdown(
        body_md,
        extensions=["extra", "tables", "fenced_code", "sane_lists", "attr_list"],
        output_format="html5",
    )
    rendered = mermaid_blocks(rendered)

    cover = f"""
    <section class="cover">
      <div class="cover-kicker">RESEARCH REPORT · 2026</div>
      <div class="cover-accent"></div>
      <h1>{html.escape(title)}</h1>
      <p class="cover-subtitle">{html.escape(subtitle)}</p>
      <div class="cover-rule"></div>
      <div class="cover-meta">
        <div><span>研究对象</span><strong>AI Commerce Studio</strong></div>
        <div><span>研究性质</span><strong>设计科学研究 · 工程实证</strong></div>
        <div><span>技术栈</span><strong>FastAPI · React · SQLite · ECharts</strong></div>
        <div><span>版本 / 日期</span><strong>v1.0.0 · 2026-12-10</strong></div>
        <div class="wide"><span>GitHub</span><strong><a href="{html.escape(github)}">{html.escape(github)}</a></strong></div>
      </div>
      <p class="cover-foot">模拟 AI 电商平台：可插拔智能体 · 串行任务编排 · 透明可复算的量化评分</p>
    </section>
    """

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<base href="{md_path.parent.resolve().as_uri()}/">
<style>
  @page {{ size: A4; }}
  * {{ box-sizing: border-box; }}
  html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  body {{
    margin: 0; color: {INK};
    font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Source Han Sans SC", sans-serif;
    font-size: 10.1pt; line-height: 1.68;
  }}
  a {{ color: {ACCENT}; text-decoration: none; word-break: break-all; }}
  .cover {{
    min-height: 238mm; padding: 12mm 4mm 6mm; display: flex; flex-direction: column;
    page-break-after: always; position: relative; overflow: hidden;
  }}
  .cover-kicker {{ font-size: 8.5pt; letter-spacing: 0.22em; color: {ACCENT}; font-weight: 700; }}
  .cover-accent {{ width: 46mm; height: 2.2mm; background: {ACCENT}; margin: 7mm 0 11mm; }}
  .cover h1 {{
    font-size: 30pt; line-height: 1.22; margin: 0; letter-spacing: -0.02em;
    max-width: 145mm; font-weight: 700;
  }}
  .cover-subtitle {{ margin: 6mm 0 0; color: #4b5563; font-size: 12.2pt; line-height: 1.6; max-width: 145mm; }}
  .cover-rule {{ height: 1px; background: #e5ddcf; margin: 16mm 0 8mm; }}
  .cover-meta {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm 8mm; font-size: 9pt; }}
  .cover-meta > div {{ border-left: 2px solid #f0e6d8; padding-left: 3mm; }}
  .cover-meta .wide {{ grid-column: 1 / -1; }}
  .cover-meta span {{ display: block; color: #8a8f98; font-size: 7.5pt; letter-spacing: 0.08em; margin-bottom: 0.8mm; }}
  .cover-meta strong {{ font-weight: 600; color: #2c3541; }}
  .cover-foot {{ margin-top: auto; color: {MUTED}; font-size: 8.5pt; border-top: 1px solid #efe9df; padding-top: 5mm; }}
  main.content {{ padding: 0 1mm; }}
  main.content > h2:first-child {{ page-break-before: avoid; }}
  h2 {{
    page-break-before: always; font-size: 17pt; line-height: 1.3; margin: 0 0 5mm;
    padding-bottom: 2.2mm; border-bottom: 2px solid {ACCENT}; color: #111827;
  }}
  h3 {{ font-size: 12.4pt; margin: 6mm 0 2.5mm; color: #1f2937; page-break-after: avoid; }}
  h4 {{ font-size: 10.8pt; margin: 4mm 0 2mm; page-break-after: avoid; }}
  p {{ margin: 0 0 3mm; text-align: justify; }}
  ul, ol {{ margin: 1.5mm 0 3.5mm; padding-left: 5.5mm; }}
  li {{ margin: 0.9mm 0; }}
  blockquote {{
    margin: 3mm 0; padding: 2.5mm 4mm; border-left: 3px solid #d9a441;
    background: #fdf9f1; color: #4b5563; font-size: 9.4pt;
  }}
  blockquote p {{ margin: 0; }}
  table {{
    width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-size: 8.5pt;
    line-height: 1.5; table-layout: fixed; word-break: break-word;
  }}
  thead {{ display: table-header-group; }}
  tr {{ page-break-inside: avoid; }}
  th, td {{ border: 0.6pt solid #e3ddd3; padding: 1.6mm 2mm; vertical-align: top; }}
  th {{ background: #f5f1ea; text-align: left; color: #374151; font-weight: 600; }}
  tbody tr:nth-child(even) td {{ background: #fcfbf8; }}
  img {{
    display: block; max-width: 100%; max-height: 205mm; width: auto; height: auto;
    margin: 4mm auto; border: 1px solid #e5ddcf; border-radius: 2mm; page-break-inside: avoid;
  }}
  pre {{
    background: #f7f4ee; border: 1px solid #eadfce; border-left: 3px solid {ACCENT};
    padding: 3mm 3.5mm; margin: 3mm 0; overflow: hidden; white-space: pre-wrap;
    word-break: break-word; page-break-inside: avoid;
  }}
  code {{
    font-family: "Cascadia Mono", Consolas, "Courier New", monospace;
    font-size: 8.2pt; color: #7c2d12;
  }}
  pre code {{ color: #374151; font-size: 8pt; }}
  .mermaid {{
    background: #fcfbf8; border: 1px solid #eadfce; border-radius: 2mm;
    padding: 4mm; margin: 3mm 0 5mm; text-align: center; page-break-inside: avoid;
  }}
  .mermaid svg {{ max-width: 100%; height: auto; }}
  hr {{ border: 0; border-top: 1px solid #e5ddcf; margin: 6mm 0; }}
  strong {{ color: #111827; }}
  @media print {{
    a[href^="http"]::after {{ content: ""; }}
  }}
</style>
</head>
<body>
{cover}
<main class="content">
{rendered}
</main>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<script>
(async () => {{
  try {{
    if (!window.mermaid) throw new Error("mermaid script not loaded");
    mermaid.initialize({{
      startOnLoad: false,
      securityLevel: "loose",
      theme: "base",
      themeVariables: {{
        fontFamily: "Microsoft YaHei, PingFang SC, sans-serif",
        primaryColor: "#fdf3e7",
        primaryTextColor: "#1f2933",
        primaryBorderColor: "#c9502c",
        lineColor: "#8a8f98",
        secondaryColor: "#eef4f0",
        tertiaryColor: "#fcfbf8"
      }}
    }});
    await mermaid.run({{ querySelector: ".mermaid" }});
    window.__mermaidDone = true;
  }} catch (error) {{
    window.__mermaidError = String(error);
    window.__mermaidDone = true;
  }}
}})();
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    print(out_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--md", default="docs/research-report.md")
    parser.add_argument("--out", default="build/research-report.html")
    args = parser.parse_args()
    build(Path(args.md), Path(args.out))


if __name__ == "__main__":
    main()
