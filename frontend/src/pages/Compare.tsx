import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, ArrowUpRight, ArrowDownRight, Minus, Scale, Timer } from "lucide-react";
import type { EChartsOption } from "echarts";
import type { RunCompare, ScoreComponent } from "../types";
import { api, errorMessage } from "../api/client";
import { fmtDate, fmtDuration, fmtMoney, fmtNumber } from "../lib/utils";
import { PageHeader } from "../components/PageHeader";
import { EChart } from "../components/EChart";
import { EmptyState, ErrorBanner, Spinner, StatusPill } from "../components/ui";

function componentsOf(compare: RunCompare): { base: ScoreComponent[]; target: ScoreComponent[] } {
  return {
    base: compare.base.scorecard?.components ?? [],
    target: compare.target.scorecard?.components ?? [],
  };
}

function deltaClass(value: number): string {
  if (value > 0.05) return "text-moss-600";
  if (value < -0.05) return "text-red-600";
  return "text-ink-400";
}

export function ComparePage() {
  const [params] = useSearchParams();
  const baseId = params.get("base") ?? "";
  const targetId = params.get("target") ?? "";
  const [data, setData] = useState<RunCompare | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!baseId || !targetId) return;
    setLoading(true);
    api
      .compare(baseId, targetId)
      .then(setData)
      .catch((exception) => setError(errorMessage(exception)))
      .finally(() => setLoading(false));
  }, [baseId, targetId]);

  const radarOption = useMemo<EChartsOption>(() => {
    if (!data) return {};
    const { base, target } = componentsOf(data);
    const baseMap = new Map(base.map((component) => [component.key, component]));
    const targetMap = new Map(target.map((component) => [component.key, component]));
    const keys = base.map((component) => component.key);
    return {
      tooltip: { trigger: "item" },
      legend: { bottom: 0, itemWidth: 10, itemHeight: 10, textStyle: { color: "#66707F", fontSize: 10 } },
      radar: {
        indicator: keys.map((key) => ({ name: baseMap.get(key)?.label ?? targetMap.get(key)?.label ?? key, max: 100 })),
        radius: "62%",
        center: ["50%", "46%"],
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
              value: keys.map((key) => baseMap.get(key)?.score ?? 0),
              name: "基准运行",
              lineStyle: { color: "#66707F", width: 1.6 },
              itemStyle: { color: "#66707F" },
              areaStyle: { color: "rgba(102,112,127,0.10)" },
            },
            {
              value: keys.map((key) => targetMap.get(key)?.score ?? 0),
              name: "对比运行",
              lineStyle: { color: "#C9502C", width: 1.8 },
              itemStyle: { color: "#C9502C" },
              areaStyle: { color: "rgba(201,80,44,0.16)" },
            },
          ],
        },
      ],
    };
  }, [data]);

  if (!baseId || !targetId) {
    return (
      <div className="animate-fade-up">
        <PageHeader eyebrow="Compare / 运行对比" title="选择两次运行进行对比" description="在任务历史中勾选任意两次运行，即可查看总分、分项指标与步骤时延差异。" />
        <EmptyState title="缺少对比参数" description="请从任务历史选择基准运行与对比运行。" action={<Link to="/history" className="btn-primary">去任务历史</Link>} />
      </div>
    );
  }

  if (loading) {
    return <div className="card p-6"><Spinner label="正在计算两次运行的差异…" /></div>;
  }

  if (error || !data) {
    return (
      <div className="space-y-4">
        <ErrorBanner message={error || "对比数据不可用"} />
        <Link to="/history" className="btn-ghost"><ArrowLeft className="h-4 w-4" />返回任务历史</Link>
      </div>
    );
  }

  const baseTotal = data.base.score_total ?? 0;
  const targetTotal = data.target.score_total ?? 0;
  const diff = data.total_diff;
  const baseUser = data.base.input_snapshot?.user?.name_masked ?? "—";
  const baseProduct = data.base.input_snapshot?.product?.title ?? "—";
  const targetUser = data.target.input_snapshot?.user?.name_masked ?? "—";
  const targetProduct = data.target.input_snapshot?.product?.title ?? "—";

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Compare / 运行对比"
        title="同一个公式，两次不同的选择"
        description="对比原始指标、加权总分与步骤时延；总分差异同时受指标分与权重影响，可回到各自详情查看公式与证据。"
        actions={
          <>
            <Link to="/history" className="btn-ghost"><ArrowLeft className="h-4 w-4" />返回历史</Link>
            <Link to={`/runs/${data.target.id}`} className="btn-primary">查看对比运行<ArrowRight className="h-4 w-4" /></Link>
          </>
        }
      />

      <div className="mb-4 grid gap-3 lg:grid-cols-2">
        {[
          { label: "基准运行", run: data.base, user: baseUser, product: baseProduct, tone: "base" },
          { label: "对比运行", run: data.target, user: targetUser, product: targetProduct, tone: "target" },
        ].map((item) => (
          <div key={item.label} className={`card overflow-hidden ${item.tone === "target" ? "border-clay-500/25" : ""}`}>
            <div className="flex items-center justify-between border-b border-ink-900/[0.06] px-4 py-2.5">
              <span className={`rounded-full px-2 py-0.5 text-[10px] ${item.tone === "base" ? "bg-ink-900/[0.06] text-ink-500" : "bg-clay-50 text-clay-700"}`}>{item.label}</span>
              <StatusPill status={item.run.status} />
            </div>
            <div className="flex items-start justify-between gap-3 px-4 py-3">
              <div className="min-w-0">
                <Link to={`/runs/${item.run.id}`} className="truncate font-display text-lg text-ink-900 hover:text-clay-700">{item.run.goal_name}</Link>
                <p className="mt-0.5 font-mono text-[9px] text-ink-300">{item.run.id}</p>
                <p className="mt-1.5 text-[11px] text-ink-500">{item.user} · {item.product}</p>
                <p className="mt-0.5 text-[10px] text-ink-400">{item.run.channel} · {item.run.tone} · {fmtDate(item.run.created_at)}</p>
              </div>
              <div className="text-right">
                <p className="font-display text-[38px] leading-none text-ink-900">{item.run.score_total?.toFixed(1) ?? "—"}</p>
                <p className="mt-1 text-[9px] text-ink-400">{item.run.scorecard?.grade ?? "—"} 级 · 总分</p>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-px border-t border-ink-900/[0.06] bg-ink-900/[0.05]">
              {[
                ["时延", fmtDuration(item.run.total_latency_ms)],
                ["成本", fmtMoney(item.run.total_cost)],
                ["Token", fmtNumber(item.run.total_tokens)],
              ].map(([label, value]) => (
                <div key={label} className="bg-white/85 px-3 py-2 text-center">
                  <p className="text-[9px] text-ink-400">{label}</p>
                  <p className="mt-0.5 font-mono text-[11px] text-ink-700">{value}</p>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className={`mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3 ${diff >= 0 ? "border-moss-500/20 bg-moss-500/[0.06]" : "border-red-200 bg-red-50/70"}`}>
        <div className="flex items-center gap-2">
          {diff > 0 ? <ArrowUpRight className="h-4 w-4 text-moss-600" /> : diff < 0 ? <ArrowDownRight className="h-4 w-4 text-red-600" /> : <Minus className="h-4 w-4 text-ink-400" />}
          <span className="text-[12px] text-ink-600">
            对比运行较基准 <span className={`font-display text-lg ${deltaClass(diff)}`}>{diff > 0 ? "+" : ""}{diff.toFixed(1)}</span> 分
          </span>
        </div>
        <span className="text-[10px] text-ink-400">
          {baseTotal.toFixed(1)} → {targetTotal.toFixed(1)} · 权重与指标均可能不同
        </span>
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <section className="card p-4 lg:col-span-5">
          <div className="mb-1">
            <p className="eyebrow">指标雷达叠加</p>
            <h2 className="mt-1 font-display text-lg text-ink-900">两次运行的分项得分</h2>
          </div>
          <EChart option={radarOption} height={350} />
        </section>

        <section className="card p-4 lg:col-span-7">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <p className="eyebrow">分项差异</p>
              <h2 className="mt-1 font-display text-lg text-ink-900">指标与权重</h2>
            </div>
            <Scale className="h-4 w-4 text-ink-300" />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-left text-[11px]">
              <thead>
                <tr className="border-b border-ink-900/[0.07]">
                  <th className="table-head py-2">指标</th>
                  <th className="table-head py-2 text-right">基准</th>
                  <th className="table-head py-2 text-right">对比</th>
                  <th className="table-head py-2 text-right">变化</th>
                  <th className="table-head py-2 text-right">权重（基准 → 对比）</th>
                </tr>
              </thead>
              <tbody>
                {data.component_diff.map((item) => (
                  <tr key={item.key} className="border-b border-ink-900/[0.05] last:border-0">
                    <td className="py-2 text-ink-600">{item.label}</td>
                    <td className="py-2 text-right font-mono text-ink-500">{item.base_score.toFixed(1)}</td>
                    <td className="py-2 text-right font-mono text-ink-700">{item.target_score.toFixed(1)}</td>
                    <td className={`py-2 text-right font-mono ${deltaClass(item.delta)}`}>{item.delta > 0 ? "+" : ""}{item.delta.toFixed(1)}</td>
                    <td className="py-2 text-right font-mono text-[10px] text-ink-400">
                      {(item.base_weight * 100).toFixed(0)}% → {(item.target_weight * 100).toFixed(0)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card p-4 lg:col-span-12">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <p className="eyebrow">步骤时延</p>
              <h2 className="mt-1 font-display text-lg text-ink-900">每一步的耗时变化</h2>
            </div>
            <Timer className="h-4 w-4 text-ink-300" />
          </div>
          <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
            {data.step_latency_diff.map((step) => (
              <div key={step.step_key} className="rounded-xl border border-ink-900/[0.07] bg-paper-50/70 p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="truncate text-[11px] font-medium text-ink-700">{step.label}</p>
                  <span className={`text-[10px] font-mono ${deltaClass(step.delta_ms)}`}>{step.delta_ms > 0 ? "+" : ""}{step.delta_ms} ms</span>
                </div>
                <div className="mt-1.5 flex items-center gap-2 text-[10px] text-ink-400">
                  <span>{fmtDuration(step.base_latency_ms)}</span>
                  <ArrowRight className="h-3 w-3" />
                  <span>{fmtDuration(step.target_latency_ms)}</span>
                </div>
                <div className="mt-1 flex gap-1">
                  {step.base_status === "missing" ? (
                    <span className="inline-flex items-center rounded-full border border-ink-200 bg-ink-50 px-2.5 py-1 text-[10px] text-ink-400">未执行</span>
                  ) : (
                    <StatusPill status={step.base_status as any} />
                  )}
                  {step.target_status === "missing" ? (
                    <span className="inline-flex items-center rounded-full border border-ink-200 bg-ink-50 px-2.5 py-1 text-[10px] text-ink-400">未执行</span>
                  ) : (
                    <StatusPill status={step.target_status as any} />
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
