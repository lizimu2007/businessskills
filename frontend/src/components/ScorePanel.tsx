import { useMemo, useState } from "react";
import { ChevronDown, Download, Gauge as GaugeIcon, Scale, Sparkles, Timer, Coins, Layers, SlidersHorizontal } from "lucide-react";
import type { EChartsOption } from "echarts";
import type { Deduction, RunDetail, ScoreResponse, TaskRun, Weights } from "../types";
import { GRADE_LABELS, WEIGHT_LABELS } from "../types";
import { fmtDuration, fmtMoney, fmtNumber } from "../lib/utils";
import { EChart } from "./EChart";
import { Modal } from "./ui";
import { WeightEditor } from "./WeightEditor";
import { useToast } from "./Toast";

function scoreColor(score: number): string {
  if (score >= 85) return "#3B735C";
  if (score >= 75) return "#BF8A28";
  if (score >= 65) return "#C9502C";
  return "#B91C1C";
}

export function GaugeChart({ total }: { total: number }) {
  const option = useMemo<EChartsOption>(
    () => ({
      series: [
        {
          type: "gauge",
          startAngle: 215,
          endAngle: -35,
          min: 0,
          max: 100,
          radius: "96%",
          center: ["50%", "58%"],
          pointer: { show: false },
          progress: {
            show: true,
            width: 12,
            roundCap: true,
            itemStyle: { color: scoreColor(total) },
          },
          axisLine: { lineStyle: { width: 12, color: [[1, "rgba(20,26,34,0.07)"]] } },
          axisTick: { show: false },
          splitLine: { show: false },
          axisLabel: { show: false },
          anchor: { show: false },
          title: { offsetCenter: [0, "54%"], fontSize: 11, color: "#66707F" },
          detail: {
            valueAnimation: true,
            offsetCenter: [0, "0%"],
            fontSize: 46,
            fontFamily: "Georgia, serif",
            color: "#141A22",
            formatter: (value: number) => `${value.toFixed(1)}`,
          },
          data: [{ value: total, name: "总分" }],
        },
      ],
    }),
    [total],
  );
  return <EChart option={option} height={208} />;
}

export function RadarChart({ components }: { components: Array<{ label: string; score: number }> }) {
  const option = useMemo<EChartsOption>(
    () => ({
      tooltip: { trigger: "item" },
      radar: {
        indicator: components.map((component) => ({ name: component.label, max: 100 })),
        radius: "64%",
        center: ["50%", "52%"],
        splitNumber: 4,
        axisName: { color: "#66707F", fontSize: 10 },
        axisLine: { lineStyle: { color: "rgba(20,26,34,0.12)" } },
        splitLine: { lineStyle: { color: "rgba(20,26,34,0.10)" } },
        splitArea: { areaStyle: { color: ["rgba(20,26,34,0.015)", "rgba(255,255,255,0)"] } },
      },
      series: [
        {
          type: "radar",
          symbolSize: 4,
          data: [
            {
              value: components.map((component) => component.score),
              name: "本次得分",
              lineStyle: { color: "#C9502C", width: 1.8 },
              itemStyle: { color: "#C9502C" },
              areaStyle: { color: "rgba(201,80,44,0.17)" },
            },
          ],
        },
      ],
    }),
    [components],
  );
  return <EChart option={option} height={248} />;
}

export function ScoreBars({ components }: { components: Array<{ label: string; score: number }> }) {
  const option = useMemo<EChartsOption>(() => {
    const ordered = [...components].reverse();
    return {
      grid: { left: 76, right: 38, top: 8, bottom: 8 },
      xAxis: {
        type: "value",
        max: 100,
        axisLabel: { color: "#9AA3B0", fontSize: 10 },
        splitLine: { lineStyle: { color: "rgba(20,26,34,0.06)" } },
      },
      yAxis: {
        type: "category",
        data: ordered.map((component) => component.label),
        axisTick: { show: false },
        axisLine: { show: false },
        axisLabel: { color: "#444E5C", fontSize: 11 },
      },
      series: [
        {
          type: "bar",
          barWidth: 8,
          data: ordered.map((component) => ({
            value: Number(component.score.toFixed(1)),
            itemStyle: { color: scoreColor(component.score), borderRadius: [0, 4, 4, 0] },
          })),
          label: {
            show: true,
            position: "right",
            color: "#444E5C",
            fontSize: 10,
            formatter: "{c}",
          },
        },
      ],
    };
  }, [components]);
  return <EChart option={option} height={240} />;
}

interface ScorePanelProps {
  run: TaskRun | RunDetail;
  score: ScoreResponse | null;
  onRecompute: (weights: Weights) => Promise<void>;
  recomputing?: boolean;
}

export function ScorePanel({ run, score, onRecompute, recomputing = false }: ScorePanelProps) {
  const toast = useToast();
  const [weightsOpen, setWeightsOpen] = useState(false);
  const [draftWeights, setDraftWeights] = useState<Weights | null>(null);
  const [showAllDeductions, setShowAllDeductions] = useState(false);
  const [showFormulas, setShowFormulas] = useState(false);

  const card = score?.scorecard ?? (run as RunDetail).scorecard ?? null;
  if (!card) {
    return (
      <div className="card p-5">
        <p className="eyebrow mb-3">评分引擎</p>
        <div className="flex items-center gap-3 rounded-xl bg-amber-50/70 px-3 py-3 text-sm text-amber-800">
          <span className="h-2 w-2 animate-pulse-soft rounded-full bg-amber-500" />
          {run.status === "running" || run.status === "pending" ? "任务执行中，评分将在全部步骤结束后生成…" : "暂无评分数据"}
        </div>
        <div className="mt-4 space-y-2">
          <div className="skeleton h-24 w-full" />
          <div className="skeleton h-3 w-4/5" />
          <div className="skeleton h-3 w-3/5" />
        </div>
      </div>
    );
  }

  const components = card.components;
  const deductions: Array<Deduction & { metric: string; key: string }> = components.flatMap((component) =>
    (component.deductions || []).map((deduction) => ({ ...deduction, metric: component.label, key: `${component.key}-${deduction.reason}` })),
  );
  const totalDeductions = deductions.reduce((sum, item) => sum + Number(item.points || 0), 0);
  const visibleDeductions = showAllDeductions ? deductions : deductions.slice(0, 6);

  const openWeights = () => {
    setDraftWeights({ ...card.weights } as Weights);
    setWeightsOpen(true);
  };

  const submitWeights = async () => {
    if (!draftWeights) return;
    try {
      await onRecompute(draftWeights);
      setWeightsOpen(false);
      toast("权重已更新，总分已按新公式重算");
    } catch (error) {
      toast(error instanceof Error ? error.message : "重算失败", "error");
    }
  };

  return (
    <div className="space-y-4">
      <section className="card overflow-hidden">
        <div className="flex items-start justify-between gap-2 border-b border-ink-900/[0.06] px-4 pb-3 pt-4">
          <div>
            <p className="eyebrow">量化评分 · {card.formula_version}</p>
            <h3 className="mt-1 font-display text-lg text-ink-900">综合得分</h3>
          </div>
          <div className="flex flex-col items-end">
            <span className="rounded-lg bg-ink-900 px-2 py-1 font-display text-lg leading-none text-paper-50">{card.grade}</span>
            <span className="mt-1 text-[10px] text-ink-400">{GRADE_LABELS[card.grade] ?? ""}</span>
          </div>
        </div>

        <div className="px-3 pt-1">
          <GaugeChart total={card.total} />
        </div>

        <div className="mx-4 mb-4 rounded-xl border border-ink-900/[0.06] bg-paper-100/60 px-3 py-2.5">
          <p className="text-[11px] leading-relaxed text-ink-500">{card.explanation}</p>
        </div>

        <div className="grid grid-cols-2 gap-px border-t border-ink-900/[0.06] bg-ink-900/[0.05]">
          {[
            { icon: Timer, label: "总时延", value: fmtDuration(run.total_latency_ms) },
            { icon: Coins, label: "模型成本", value: fmtMoney(run.total_cost) },
            { icon: Layers, label: "Token", value: fmtNumber(run.total_tokens) },
            { icon: Sparkles, label: "降级 / 失败", value: `${run.degraded_steps} / ${run.failed_steps}` },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.label} className="bg-white/85 px-3.5 py-3">
                <p className="flex items-center gap-1 text-[10px] text-ink-400">
                  <Icon className="h-3 w-3" />
                  {item.label}
                </p>
                <p className="mt-1 font-display text-[17px] tabular-nums text-ink-900">{item.value}</p>
              </div>
            );
          })}
        </div>
      </section>

      <section className="card p-4">
        <div className="mb-1 flex items-center justify-between">
          <div>
            <p className="eyebrow">能力雷达</p>
            <h3 className="mt-1 font-display text-base text-ink-900">八项指标</h3>
          </div>
          <GaugeIcon className="h-4 w-4 text-ink-300" />
        </div>
        <RadarChart components={components} />
      </section>

      <section className="card p-4">
        <div className="mb-2 flex items-center justify-between">
          <div>
            <p className="eyebrow">分项得分</p>
            <h3 className="mt-1 font-display text-base text-ink-900">横向对比</h3>
          </div>
          <Scale className="h-4 w-4 text-ink-300" />
        </div>
        <ScoreBars components={components} />
      </section>

      <section className="card p-4">
        <div className="flex items-start justify-between gap-2">
          <div>
            <p className="eyebrow">扣分原因</p>
            <h3 className="mt-1 font-display text-base text-ink-900">共 {deductions.length} 条 · 合计 {totalDeductions.toFixed(1)} 分</h3>
          </div>
          <button type="button" onClick={openWeights} className="btn-subtle !px-2.5 !py-1.5 text-[11px]">
            <SlidersHorizontal className="h-3.5 w-3.5" />
            调权重
          </button>
        </div>

        {deductions.length === 0 ? (
          <p className="mt-3 rounded-lg bg-moss-500/[0.07] px-3 py-2.5 text-xs text-moss-600">本次没有扣分项，所有指标均达到目标。</p>
        ) : (
          <div className="mt-3 space-y-2">
            {visibleDeductions.map((item) => (
              <div key={item.key} className="rounded-lg border border-ink-900/[0.06] bg-paper-50/70 px-3 py-2">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-[12px] font-medium leading-snug text-ink-700">{item.reason}</p>
                  <span className="shrink-0 rounded bg-red-50 px-1.5 py-0.5 text-[10px] font-medium text-red-600">−{Number(item.points).toFixed(1)}</span>
                </div>
                <p className="mt-0.5 text-[10px] text-ink-400">{item.metric}</p>
                {item.evidence ? <p className="mt-1 line-clamp-2 text-[10px] leading-relaxed text-ink-400">{item.evidence}</p> : null}
              </div>
            ))}
            {deductions.length > 6 ? (
              <button type="button" className="text-[11px] text-clay-600 hover:underline" onClick={() => setShowAllDeductions((prev) => !prev)}>
                {showAllDeductions ? "收起" : `展开全部 ${deductions.length} 条`}
              </button>
            ) : null}
          </div>
        )}
      </section>

      <section className="card p-4">
        <button type="button" className="flex w-full items-center justify-between" onClick={() => setShowFormulas((prev) => !prev)}>
          <div className="text-left">
            <p className="eyebrow">可复算明细</p>
            <h3 className="mt-1 font-display text-base text-ink-900">公式 · 权重 · 输入值</h3>
          </div>
          <ChevronDown className={`h-4 w-4 text-ink-400 transition ${showFormulas ? "rotate-180" : ""}`} />
        </button>
        {showFormulas ? (
          <div className="mt-3 space-y-2">
            {components.map((component) => (
              <details key={component.key} className="rounded-lg border border-ink-900/[0.06] bg-paper-50/70 px-3 py-2">
                <summary className="flex cursor-pointer items-center justify-between gap-2 text-[12px]">
                  <span className="font-medium text-ink-700">{component.label}</span>
                  <span className="font-mono text-[11px] text-ink-500">
                    {component.score.toFixed(1)} × {(component.weight * 100).toFixed(1)}% = {component.weighted.toFixed(2)}
                  </span>
                </summary>
                <p className="mt-1.5 text-[10px] leading-relaxed text-ink-400">{component.formula}</p>
                <pre className="mt-1.5 max-h-40 overflow-auto rounded-md bg-ink-900/[0.04] p-2 font-mono text-[10px] leading-relaxed text-ink-500">
                  {JSON.stringify(component.inputs, null, 2)}
                </pre>
              </details>
            ))}
          </div>
        ) : null}
      </section>

      {score?.step_cards?.length ? (
        <section className="card p-4">
          <p className="eyebrow mb-2">步骤质量</p>
          <div className="space-y-1.5">
            {score.step_cards.map((stepCard, index) => {
              const step = (run as RunDetail).steps?.find((item) => item.id === stepCard.step_id);
              return (
                <div key={stepCard.id} className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="truncate text-ink-500">
                    {index + 1}. {step?.label ?? "步骤"}
                  </span>
                  <span className="font-mono text-ink-700">{stepCard.total.toFixed(1)}</span>
                </div>
              );
            })}
          </div>
        </section>
      ) : null}

      <div className="flex gap-2">
        <a href={`/api/runs/${run.id}/export?format=json`} className="btn-ghost flex-1 !py-2 text-[11px]" target="_blank" rel="noreferrer">
          <Download className="h-3.5 w-3.5" />
          JSON
        </a>
        <a href={`/api/runs/${run.id}/export?format=csv`} className="btn-ghost flex-1 !py-2 text-[11px]" target="_blank" rel="noreferrer">
          <Download className="h-3.5 w-3.5" />
          CSV
        </a>
      </div>

      <Modal
        open={weightsOpen}
        onClose={() => setWeightsOpen(false)}
        title="调整评分权重"
        subtitle="修改后立即按新公式重算总分，原始指标分不会改变。权重会自动归一化。"
        width="max-w-xl"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setWeightsOpen(false)} disabled={recomputing}>
              取消
            </button>
            <button type="button" className="btn-accent" onClick={submitWeights} disabled={recomputing || !draftWeights}>
              {recomputing ? "重算中…" : "保存并重算"}
            </button>
          </>
        }
      >
        {draftWeights ? <WeightEditor weights={draftWeights} onChange={setDraftWeights} disabled={recomputing} /> : null}
        <p className="mt-4 text-[11px] leading-relaxed text-ink-400">
          提示：权重变更只影响加权总分，不会改变各指标的原始得分、证据与扣分原因，因此结果可复算。
        </p>
      </Modal>
    </div>
  );
}
