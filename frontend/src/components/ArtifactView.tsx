import { useState } from "react";
import type { ReactNode } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, Quote, ShieldAlert, XCircle } from "lucide-react";
import type { StepRun } from "../types";
import { fmtDuration, fmtMoney, fmtNumber, prettyJson } from "../lib/utils";
import { CopyButton } from "./ui";

function Panel({ title, children, hint }: { title: string; children: ReactNode; hint?: string }) {
  return (
    <section className="rounded-xl border border-ink-900/[0.07] bg-paper-50/70 p-3.5">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink-400">{title}</h4>
        {hint ? <span className="text-[10px] text-ink-300">{hint}</span> : null}
      </div>
      {children}
    </section>
  );
}

function ScoreBar({ value, color = "bg-clay-500" }: { value: number; color?: string }) {
  return (
    <div className="h-1.5 w-full rounded-full bg-ink-900/[0.07]">
      <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
    </div>
  );
}

function ProfileView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <div className="rounded-xl border border-clay-500/20 bg-clay-50/60 p-3.5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <p className="text-[10px] uppercase tracking-[0.16em] text-clay-600/70">消费人格</p>
            <h3 className="mt-0.5 font-display text-xl text-ink-900">{data.persona_name}</h3>
          </div>
          <span className="chip">置信度 {Number(data.confidence ?? 0).toFixed(2)}</span>
        </div>
        <p className="mt-2 text-[12px] leading-relaxed text-ink-600">{data.persona_summary}</p>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <Panel title="生命周期洞察">
          <p className="text-[12px] leading-relaxed text-ink-600">{data.lifecycle_insight}</p>
        </Panel>
        <Panel title="消费力">
          <div className="flex items-center gap-2">
            <span className="rounded bg-ink-900 px-2 py-0.5 text-[10px] text-paper-50">{data.consumption_power?.level}</span>
            <span className="text-[11px] text-ink-400">{data.consumption_power?.reason}</span>
          </div>
        </Panel>
      </div>
      <Panel title="核心需求">
        <ul className="space-y-1.5 text-[12px] leading-relaxed text-ink-600">
          {(data.core_needs || []).map((item: string, index: number) => (
            <li key={index} className="flex gap-2">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-clay-500" />
              {item}
            </li>
          ))}
        </ul>
      </Panel>
      <div className="grid gap-2 sm:grid-cols-2">
        <Panel title="决策风格">
          <p className="text-[12px] text-ink-600">{data.decision_style}</p>
        </Panel>
        <Panel title="推荐沟通角度">
          <p className="text-[12px] text-ink-600">{data.preferred_angle}</p>
        </Panel>
      </div>
      <Panel title="证据链">
        <div className="space-y-2">
          {(data.evidence || []).map((item: any, index: number) => (
            <div key={index} className="flex flex-wrap items-baseline gap-x-2 text-[11px]">
              <code className="rounded bg-ink-900/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-ink-500">{item.field}</code>
              <span className="text-ink-700">{String(item.value)}</span>
              <span className="text-ink-400">— {item.insight}</span>
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="风险提示">
        <div className="flex flex-wrap gap-1.5">
          {(data.risk_flags || []).map((item: string, index: number) => (
            <span key={index} className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-1 text-[10px] text-amber-700">
              <AlertTriangle className="h-3 w-3" />
              {item}
            </span>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function SellingPointsView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <p className="rounded-lg bg-ink-900/[0.035] px-3 py-2 text-[12px] leading-relaxed text-ink-600">{data.summary}</p>
      <div className="space-y-2">
        {(data.core_selling_points || []).map((item: any, index: number) => (
          <div key={index} className="rounded-xl border border-ink-900/[0.07] bg-white/70 p-3">
            <div className="flex items-center gap-2">
              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-ink-900 text-[10px] text-paper-50">{item.priority}</span>
              <p className="flex-1 text-[13px] font-medium text-ink-800">{item.point}</p>
            </div>
            <div className="mt-2 grid gap-1 text-[11px] text-ink-500 sm:grid-cols-2">
              <p>
                <span className="text-ink-300">依据：</span>
                {item.evidence}
              </p>
              <p>
                <span className="text-ink-300">佐证：</span>
                {item.proof}
              </p>
            </div>
          </div>
        ))}
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <Panel title="差异化">
          <ul className="space-y-1.5 text-[11px] text-ink-600">
            {(data.differentiators || []).map((item: string, index: number) => (
              <li key={index}>· {item}</li>
            ))}
          </ul>
        </Panel>
        <Panel title="异议处理">
          <div className="space-y-2 text-[11px]">
            {(data.objection_handling || []).map((item: any, index: number) => (
              <div key={index}>
                <p className="font-medium text-ink-700">Q：{item.objection}</p>
                <p className="mt-0.5 text-ink-500">A：{item.response}</p>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}

function AudienceView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <p className="rounded-lg bg-ink-900/[0.035] px-3 py-2 text-[12px] leading-relaxed text-ink-600">{data.insight}</p>
      <div className="space-y-2.5">
        {(data.segments || []).map((segment: any, index: number) => (
          <div key={index} className="rounded-xl border border-ink-900/[0.07] bg-white/70 p-3">
            <div className="flex items-center justify-between gap-2">
              <p className="text-[13px] font-medium text-ink-800">{segment.name}</p>
              <span className="font-display text-lg text-clay-600">{Number(segment.share).toFixed(1)}%</span>
            </div>
            <div className="mt-1.5">
              <ScoreBar value={Number(segment.share)} color={index === 0 ? "bg-clay-500" : index === 1 ? "bg-gold-400" : "bg-moss-400"} />
            </div>
            <p className="mt-2 text-[11px] leading-relaxed text-ink-500">{segment.description}</p>
            <p className="mt-1 text-[11px] text-ink-600">
              <span className="text-ink-300">沟通角度：</span>
              {segment.message_angle}
            </p>
            <div className="mt-1.5 flex flex-wrap gap-1">
              {(segment.channels || []).map((channel: string) => (
                <span key={channel} className="tag">{channel}</span>
              ))}
            </div>
          </div>
        ))}
      </div>
      {data.stats_basis ? (
        <Panel title="统计依据" hint={`样本 ${data.stats_basis.sample_size ?? 0}`}>
          <div className="flex flex-wrap gap-1.5">
            {(data.stats_basis.top_tags || []).map((tag: string) => (
              <span key={tag} className="tag">{tag}</span>
            ))}
          </div>
          <pre className="mt-2 max-h-32 overflow-auto rounded-md bg-ink-900/[0.04] p-2 font-mono text-[10px] text-ink-500">
            {prettyJson({
              city_tier: data.stats_basis.city_tier_distribution,
              lifecycle: data.stats_basis.lifecycle_distribution,
            })}
          </pre>
        </Panel>
      ) : null}
    </div>
  );
}

function CopyView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-[11px] text-ink-400">
        <span className="chip">{data.copies?.length ?? 0} 条文案</span>
        {(data.selling_points_used || []).map((point: string) => (
          <span key={point} className="tag">覆盖：{point}</span>
        ))}
      </div>
      <div className="space-y-3">
        {(data.copies || []).map((copy: any, index: number) => (
          <article key={copy.id || index} className="rounded-xl border border-ink-900/[0.07] bg-white/75 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded-full bg-ink-900 px-2 py-0.5 text-[10px] text-paper-50">
                {String(index + 1).padStart(2, "0")} · {copy.angle}
              </span>
              <span className="text-[10px] text-ink-400">
                {copy.channel} · {copy.word_count} 字
              </span>
            </div>
            <h4 className="mt-2 text-[15px] font-semibold leading-snug text-ink-900">{copy.title}</h4>
            <p className="mt-2 whitespace-pre-wrap text-[12px] leading-[1.85] text-ink-600">{copy.body}</p>
            <p className="mt-2 rounded-md bg-clay-50 px-2 py-1.5 text-[11px] font-medium text-clay-700">CTA：{copy.cta}</p>
            <div className="mt-2 flex flex-wrap items-center gap-1">
              {(copy.hashtags || []).map((tag: string) => (
                <span key={tag} className="text-[10px] text-clay-600">{tag}</span>
              ))}
            </div>
            {copy.evidence ? <p className="mt-1 text-[10px] text-ink-300">依据：{copy.evidence}</p> : null}
          </article>
        ))}
      </div>
    </div>
  );
}

function PromoView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-[11px]">
        <span className="chip">{data.strategy_name}</span>
        <span className="chip">预计提升 {Number(data.expected_uplift).toFixed(1)}%</span>
      </div>
      <Panel title="价格阶梯">
        <div className="space-y-1.5">
          {(data.tiers || []).map((tier: any, index: number) => (
            <div key={index} className="flex items-center justify-between gap-2 rounded-lg bg-white/70 px-2.5 py-2 text-[11px]">
              <span className="text-ink-500">满 {Number(tier.threshold).toFixed(0)} 元</span>
              <span className="font-medium text-clay-600">{tier.discount}</span>
              <span className="max-w-[52%] text-right text-[10px] text-ink-400">{tier.description}</span>
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="券包">
        <div className="space-y-1.5">
          {(data.coupon_plan || []).map((coupon: any, index: number) => (
            <div key={index} className="flex items-center justify-between gap-2 text-[11px]">
              <span className="text-ink-700">{coupon.name}</span>
              <span className="font-medium text-clay-600">¥{coupon.face_value}</span>
              <span className="text-ink-400">{coupon.condition}</span>
              <span className="tag">{coupon.channel}</span>
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="预算分配">
        <div className="space-y-2">
          {(data.budget_allocation || []).map((item: any) => (
            <div key={item.item}>
              <div className="flex justify-between text-[11px] text-ink-500">
                <span>{item.item}</span>
                <span>¥{item.amount} · {item.percent}%</span>
              </div>
              <ScoreBar value={Number(item.percent)} color="bg-gold-400" />
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="护栏与理由">
        <ul className="space-y-1 text-[11px] text-ink-500">
          {(data.guardrails || []).map((item: string, index: number) => (
            <li key={index}>· {item}</li>
          ))}
        </ul>
        <p className="mt-2 text-[11px] text-ink-500">{data.rationale}</p>
      </Panel>
    </div>
  );
}

function CampaignView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-3">
      <div className="rounded-xl border border-ink-900/[0.07] bg-ink-900 p-3.5 text-paper-100">
        <p className="text-[10px] uppercase tracking-[0.16em] text-paper-400/60">Campaign</p>
        <h3 className="mt-0.5 font-display text-lg">{data.campaign_name}</h3>
        <p className="mt-1.5 text-[11px] leading-relaxed text-paper-300/80">{data.big_idea}</p>
        <div className="mt-2 flex gap-4 text-[11px]">
          <span>GMV 目标 ¥{fmtNumber(data.kpi_targets?.gmv)}</span>
          <span>ROI {data.kpi_targets?.roi}</span>
          <span>转化 {data.kpi_targets?.conversion_rate}%</span>
        </div>
      </div>
      <div className="space-y-2">
        {(data.phases || []).map((phase: any, index: number) => (
          <div key={index} className="rounded-xl border border-ink-900/[0.07] bg-white/70 p-3">
            <div className="flex items-center justify-between">
              <p className="text-[13px] font-medium text-ink-800">{phase.phase}</p>
              <span className="tag">{phase.days}</span>
            </div>
            <ul className="mt-1.5 space-y-1 text-[11px] leading-relaxed text-ink-500">
              {(phase.actions || []).map((action: string, actionIndex: number) => (
                <li key={actionIndex}>· {action}</li>
              ))}
            </ul>
            <p className="mt-1 text-[10px] text-moss-600">KPI：{phase.kpi}</p>
          </div>
        ))}
      </div>
      <Panel title="渠道预算">
        <div className="space-y-1.5 text-[11px]">
          {(data.channel_mix || []).map((channel: any) => (
            <div key={channel.channel} className="flex items-center justify-between">
              <span className="text-ink-600">{channel.channel}</span>
              <span className="text-ink-400">¥{fmtNumber(channel.budget)} · {channel.role}</span>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function ReviewView({ data }: { data: Record<string, any> }) {
  const sentiment = data.sentiment || {};
  const positive = Number(sentiment.positive || 0);
  const neutral = Number(sentiment.neutral || 0);
  const negative = Number(sentiment.negative || 0);
  return (
    <div className="space-y-3">
      <Panel title="情感分布">
        <div className="flex h-3 w-full overflow-hidden rounded-full">
          <div className="bg-moss-500" style={{ width: `${positive}%` }} />
          <div className="bg-gold-400" style={{ width: `${neutral}%` }} />
          <div className="bg-red-500" style={{ width: `${negative}%` }} />
        </div>
        <div className="mt-1.5 flex gap-3 text-[10px] text-ink-400">
          <span>好评 {positive}%</span>
          <span>中性 {neutral}%</span>
          <span>差评 {negative}%</span>
        </div>
      </Panel>
      <Panel title="好评主题">
        <div className="space-y-2">
          {(data.praise_topics || []).map((topic: any, index: number) => (
            <div key={index} className="text-[11px]">
              <div className="flex justify-between text-ink-600">
                <span>{topic.topic}</span>
                <span>{topic.mention} 次</span>
              </div>
              <p className="mt-0.5 flex gap-1 text-[10px] text-ink-400">
                <Quote className="h-3 w-3 shrink-0" />
                {topic.quote}
              </p>
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="差评与改进">
        <div className="space-y-2">
          {(data.complaint_topics || []).map((topic: any, index: number) => (
            <div key={index} className="rounded-lg bg-red-50/50 px-2.5 py-1.5 text-[11px]">
              <div className="flex justify-between text-red-700">
                <span>{topic.topic}</span>
                <span>{topic.mention} 次</span>
              </div>
              <p className="mt-0.5 text-ink-500">“{topic.quote}”</p>
              <p className="mt-0.5 text-ink-400">建议：{topic.suggestion}</p>
            </div>
          ))}
        </div>
      </Panel>
      <p className="text-[12px] text-ink-600">{data.insight_summary}</p>
    </div>
  );
}

function ServiceView({ data }: { data: Record<string, any> }) {
  return (
    <div className="space-y-2.5">
      {(data.scripts || []).map((script: any, index: number) => (
        <div key={index} className="rounded-xl border border-ink-900/[0.07] bg-white/70 p-3">
          <div className="flex items-center justify-between">
            <p className="text-[13px] font-medium text-ink-800">{script.scenario}</p>
            <span className="tag">{script.trigger}</span>
          </div>
          <p className="mt-1.5 whitespace-pre-wrap rounded-lg bg-ink-900/[0.035] px-2.5 py-2 text-[11px] leading-relaxed text-ink-600">{script.content}</p>
          <p className="mt-1 text-[10px] text-clay-600">下一步：{script.cta}</p>
        </div>
      ))}
      <Panel title="禁用表达">
        <div className="flex flex-wrap gap-1">
          {(data.forbidden_phrases || []).map((phrase: string) => (
            <span key={phrase} className="rounded bg-red-50 px-1.5 py-0.5 text-[10px] text-red-600">{phrase}</span>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function ComplianceView({ data }: { data: Record<string, any> }) {
  const passed = Boolean(data.passed);
  return (
    <div className="space-y-3">
      <div className={`flex items-center gap-3 rounded-xl border p-3 ${passed ? "border-moss-500/20 bg-moss-500/[0.06]" : "border-red-200 bg-red-50/70"}`}>
        {passed ? <CheckCircle2 className="h-5 w-5 text-moss-600" /> : <ShieldAlert className="h-5 w-5 text-red-600" />}
        <div className="flex-1">
          <p className={`text-[13px] font-medium ${passed ? "text-moss-600" : "text-red-700"}`}>
            {passed ? "合规审查通过" : "存在合规风险，建议修改后上线"}
          </p>
          <p className="mt-0.5 text-[11px] leading-relaxed text-ink-500">{data.summary}</p>
        </div>
        <span className={`rounded-md px-2 py-1 text-[10px] font-medium ${passed ? "bg-moss-500 text-white" : "bg-red-600 text-white"}`}>
          风险 {data.risk_level}
        </span>
      </div>
      {data.violations?.length ? (
        <Panel title={`违规明细 · ${data.violations.length} 条`}>
          <div className="space-y-2">
            {data.violations.map((violation: any, index: number) => (
              <div key={index} className="rounded-lg border border-red-100 bg-white/70 px-2.5 py-2 text-[11px]">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="rounded bg-red-100 px-1.5 py-0.5 font-medium text-red-700">{violation.term}</span>
                  <span className="tag">{violation.type_label}</span>
                  <span className="text-[10px] text-ink-400">{violation.step_label} / {violation.field}</span>
                  <span className="ml-auto text-[10px] font-medium text-red-600">−{violation.deduction}</span>
                </div>
                <p className="mt-1 text-ink-500">{violation.snippet}</p>
                <p className="mt-0.5 text-[10px] text-ink-400">{violation.suggestion}</p>
              </div>
            ))}
          </div>
        </Panel>
      ) : (
        <p className="rounded-lg bg-white/70 px-3 py-2 text-[11px] text-ink-400">未命中绝对化用语、敏感词或价格口径问题。</p>
      )}
      <Panel title="价格一致性">
        <p className="text-[11px] text-ink-500">
          {data.price_consistency?.passed ? "通过" : "未通过"} · {data.price_consistency?.detail}
        </p>
      </Panel>
      <Panel title="修改建议">
        <ul className="space-y-1 text-[11px] text-ink-500">
          {(data.fixes || []).map((fix: string, index: number) => (
            <li key={index}>· {fix}</li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}

function QualityView({ data }: { data: Record<string, any> }) {
  const pass = data.verdict === "pass";
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between rounded-xl border border-ink-900/[0.07] bg-white/70 px-3 py-2.5">
        <div className="flex items-center gap-2">
          {pass ? <CheckCircle2 className="h-5 w-5 text-moss-600" /> : <AlertTriangle className="h-5 w-5 text-amber-600" />}
          <div>
            <p className="text-[13px] font-medium text-ink-800">{pass ? "评审通过" : "需要修改"}</p>
            <p className="text-[10px] text-ink-400">综合 {Number(data.overall).toFixed(1)} / 100</p>
          </div>
        </div>
        <span className="font-display text-2xl text-ink-900">{Number(data.overall).toFixed(1)}</span>
      </div>
      <div className="space-y-2">
        {(data.dimensions || []).map((dimension: any) => (
          <div key={dimension.name}>
            <div className="flex justify-between text-[11px] text-ink-500">
              <span>{dimension.name}</span>
              <span>{Number(dimension.score).toFixed(1)}</span>
            </div>
            <ScoreBar value={Number(dimension.score)} color={dimension.score >= 85 ? "bg-moss-500" : dimension.score >= 70 ? "bg-gold-400" : "bg-clay-500"} />
            <p className="mt-0.5 text-[10px] text-ink-400">{dimension.comment}</p>
          </div>
        ))}
      </div>
      <Panel title="问题清单">
        <div className="space-y-1.5 text-[11px]">
          {(data.issues || []).map((issue: any, index: number) => (
            <div key={index} className="flex gap-2">
              <span className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] ${issue.severity === "高" ? "bg-red-50 text-red-600" : issue.severity === "中" ? "bg-amber-50 text-amber-700" : "bg-ink-900/5 text-ink-500"}`}>
                {issue.severity}
              </span>
              <div>
                <p className="text-ink-700">{issue.issue}</p>
                <p className="text-[10px] text-ink-400">{issue.suggestion}</p>
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function GenericView({ data }: { data: Record<string, any> }) {
  const labels: Record<string, string> = {
    summary: "摘要",
    insight: "洞察",
    recommendation: "建议",
    key_points: "关键要点",
    tips: "建议",
    channel_score: "渠道适配分",
    confidence: "置信度",
    action_items: "行动项",
    risks: "风险",
    highlights: "亮点",
  };
  const label = (key: string) => labels[key] || key;
  const entries = Object.entries(data).filter(([key]) => !key.startsWith("_"));
  const summary = data.summary || data.insight || data.recommendation;
  const numeric = entries.filter(([, value]) => typeof value === "number" || typeof value === "boolean");
  const listFields = entries.filter(([, value]) => Array.isArray(value) && value.every((item) => typeof item === "string"));
  const unknown = Object.fromEntries(
    entries.filter(
      ([key, value]) =>
        !["summary", "insight", "recommendation", "confidence", "channel_score"].includes(key) &&
        typeof value !== "number" &&
        typeof value !== "boolean" &&
        !(Array.isArray(value) && value.every((item) => typeof item === "string")),
    ),
  );
  if (!summary && numeric.length === 0 && listFields.length === 0) {
    return <pre className="json-block">{prettyJson(data)}</pre>;
  }
  return (
    <div className="space-y-3">
      {summary ? (
        <div className="rounded-xl border border-clay-500/20 bg-clay-50/60 p-3.5">
          <p className="text-[10px] uppercase tracking-[0.16em] text-clay-600/70">结构化结论</p>
          <p className="mt-1 text-[13px] leading-relaxed text-ink-700">{String(summary)}</p>
        </div>
      ) : null}
      {numeric.length ? (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {numeric.map(([key, value]) => (
            <div key={key} className="rounded-xl border border-ink-900/[0.06] bg-white/70 p-3">
              <p className="text-[10px] text-ink-400">{label(key)}</p>
              <p className="mt-0.5 font-display text-xl text-ink-900">{typeof value === "boolean" ? (value ? "是" : "否") : value}</p>
            </div>
          ))}
        </div>
      ) : null}
      {listFields.map(([key, value]) => (
        <Panel key={key} title={label(key)}>
          <ul className="space-y-1.5 text-[12px] leading-relaxed text-ink-600">
            {(value as string[]).map((item, index) => (
              <li key={index} className="flex gap-2">
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-clay-500" />
                {item}
              </li>
            ))}
          </ul>
        </Panel>
      ))}
      {Object.keys(unknown).length ? (
        <details className="rounded-xl border border-ink-900/[0.06] bg-paper-50/70 p-3">
          <summary className="cursor-pointer text-[11px] text-ink-400">查看其余字段</summary>
          <pre className="mt-2 max-h-64 overflow-auto rounded-md bg-ink-900/[0.04] p-2 font-mono text-[10px] text-ink-500">{prettyJson(unknown)}</pre>
        </details>
      ) : null}
    </div>
  );
}

export function ArtifactView({ step }: { step: StepRun }) {
  const [raw, setRaw] = useState(false);
  const data = step.output || {};
  const degraded = Boolean((data as any)._degraded);

  const render = () => {
    if (!Object.keys(data).length) return <p className="py-8 text-center text-sm text-ink-400">该步骤暂无结构化产物</p>;
    if (degraded) return <pre className="json-block">{prettyJson(data)}</pre>;
    switch (step.agent_key) {
      case "user_portrait":
        return <ProfileView data={data} />;
      case "selling_points":
        return <SellingPointsView data={data} />;
      case "audience_segments":
        return <AudienceView data={data} />;
      case "marketing_copy":
        return <CopyView data={data} />;
      case "promo_strategy":
        return <PromoView data={data} />;
      case "campaign_plan":
        return <CampaignView data={data} />;
      case "review_insights":
        return <ReviewView data={data} />;
      case "service_scripts":
        return <ServiceView data={data} />;
      case "compliance_check":
        return <ComplianceView data={data} />;
      case "quality_review":
        return <QualityView data={data} />;
      case "recommendation":
        return <pre className="json-block">{prettyJson(data)}</pre>;
      default:
        return <GenericView data={data} />;
    }
  };

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] ${step.degraded ? "bg-orange-50 text-orange-700" : "bg-moss-500/10 text-moss-600"}`}>
          {step.degraded ? <AlertTriangle className="h-3 w-3" /> : <CheckCircle2 className="h-3 w-3" />}
          {step.degraded ? "降级产物" : "结构化产物"}
        </span>
        <span className="chip">{step.agent_name} v{step.agent_version}</span>
        <span className="chip">{step.model_used || "mock"}</span>
        <span className="chip">{fmtDuration(step.latency_ms)}</span>
        <span className="chip">{fmtNumber(step.tokens)} tokens</span>
        <span className="chip">{fmtMoney(step.cost)}</span>
        {step.attempts > 1 ? <span className="chip">重试 {step.attempts - 1} 次</span> : null}
        <div className="ml-auto flex items-center gap-2">
          <button type="button" className="text-[11px] text-ink-400 underline-offset-2 hover:text-ink-700 hover:underline" onClick={() => setRaw((prev) => !prev)}>
            {raw ? "看结构化视图" : "看原始 JSON"}
          </button>
          <CopyButton value={prettyJson(data)} label="复制 JSON" />
        </div>
      </div>

      {degraded ? (
        <div className="mb-3 rounded-xl border border-orange-200 bg-orange-50/70 px-3 py-2.5 text-[11px] leading-relaxed text-orange-800">
          <p className="font-medium">该步骤未成功执行，以下为显式降级占位。</p>
          <p className="mt-0.5">{(data as any)._degraded_reason || step.error}</p>
          <p className="mt-0.5 text-orange-600">{(data as any)._notice}</p>
        </div>
      ) : null}
      {step.fallback_reason ? (
        <div className="mb-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-[11px] text-amber-800">
          <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          {step.fallback_reason}
        </div>
      ) : null}

      {raw ? <pre className="json-block">{prettyJson(data)}</pre> : render()}

      {step.error && !degraded ? <p className="mt-3 text-[11px] text-red-600">{step.error}</p> : null}
    </div>
  );
}

export function StepMetaCollapse({ step }: { step: StepRun }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-3">
      <button type="button" onClick={() => setOpen((prev) => !prev)} className="flex items-center gap-1 text-[11px] text-ink-400">
        <ChevronDown className={`h-3 w-3 transition ${open ? "rotate-180" : ""}`} />
        输入快照与提示词
      </button>
      {open ? (
        <div className="mt-2 space-y-2">
          <pre className="json-block max-h-64">{prettyJson(step.input_snapshot)}</pre>
          <pre className="json-block max-h-64">{step.prompt_preview || "（无提示词预览）"}</pre>
        </div>
      ) : null}
    </div>
  );
}
