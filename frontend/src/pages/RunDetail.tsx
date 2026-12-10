import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Circle,
  Clock3,
  Download,
  FileJson,
  Gauge,
  Loader2,
  RefreshCw,
  RotateCcw,
  Scale,
  Sparkles,
  Terminal,
  Timer,
  XCircle,
} from "lucide-react";
import type { RunDetail, ScoreResponse, StepRun } from "../types";
import { STATUS_LABELS } from "../types";
import { api, errorMessage } from "../api/client";
import { fmtDate, fmtDuration, fmtMoney, fmtNumber } from "../lib/utils";
import { useToast } from "../components/Toast";
import { ArtifactView, StepMetaCollapse } from "../components/ArtifactView";
import { ScorePanel } from "../components/ScorePanel";
import { EmptyState, ErrorBanner, ProgressBar, Spinner, StatusPill } from "../components/ui";
import { StatusPill as Pill } from "../components/ui";

type TabKey = "artifact" | "logs" | "input";

function StepIcon({ status }: { status: string }) {
  if (status === "success") return <CheckCircle2 className="h-4 w-4 text-moss-600" />;
  if (status === "degraded") return <AlertTriangle className="h-4 w-4 text-orange-600" />;
  if (status === "failed") return <XCircle className="h-4 w-4 text-red-600" />;
  if (status === "running") return <Loader2 className="h-4 w-4 animate-spin text-amber-600" />;
  return <Circle className="h-4 w-4 text-ink-300" />;
}

export function RunDetailPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [score, setScore] = useState<ScoreResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedStepId, setSelectedStepId] = useState<string | null>(null);
  const [tab, setTab] = useState<TabKey>("artifact");
  const [recomputing, setRecomputing] = useState(false);
  const [rerunning, setRerunning] = useState(false);
  const [allLogs, setAllLogs] = useState(false);

  const load = useCallback(
    async (silent = false) => {
      if (!id) return;
      try {
        const data = await api.run(id);
        setDetail(data);
        setError("");
        if (["success", "failed", "degraded"].includes(data.status)) {
          try {
            const scoreData = await api.runScore(id);
            setScore(scoreData);
          } catch {
            /* score can be missing on legacy runs */
          }
        }
      } catch (exception) {
        if (!silent) setError(errorMessage(exception));
      } finally {
        setLoading(false);
      }
    },
    [id],
  );

  useEffect(() => {
    setLoading(true);
    setDetail(null);
    setScore(null);
    setSelectedStepId(null);
    void load();
  }, [id, load]);

  useEffect(() => {
    if (!detail || !["pending", "running"].includes(detail.status)) return;
    const timer = window.setInterval(() => {
      void load(true);
    }, 1200);
    return () => window.clearInterval(timer);
  }, [detail?.status, load]);

  useEffect(() => {
    if (!detail || selectedStepId) return;
    const first = detail.steps[0];
    if (first) setSelectedStepId(first.id);
  }, [detail, selectedStepId]);

  const selectedStep: StepRun | null = useMemo(
    () => detail?.steps.find((step) => step.id === selectedStepId) ?? null,
    [detail, selectedStepId],
  );

  const finishedSteps = detail ? detail.steps.filter((step) => ["success", "degraded", "failed"].includes(step.status)).length : 0;
  const running = detail ? ["pending", "running"].includes(detail.status) : false;

  const recompute = async (weights: RunDetail["weights"]) => {
    setRecomputing(true);
    try {
      const result = await api.recomputeScore(id, weights);
      setScore(result);
      await load(true);
    } finally {
      setRecomputing(false);
    }
  };

  const rerun = async () => {
    setRerunning(true);
    try {
      const created = await api.rerun(id);
      toast("已创建重跑任务");
      navigate(`/runs/${created.id}`);
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setRerunning(false);
    }
  };

  if (loading) {
    return (
      <div className="card p-6">
        <Spinner label="正在载入运行详情…" />
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="space-y-4">
        <ErrorBanner message={error || "运行不存在"} onRetry={() => void load()} />
        <Link to="/history" className="btn-ghost">
          <ArrowLeft className="h-4 w-4" />
          返回任务历史
        </Link>
      </div>
    );
  }

  const logs = allLogs || !selectedStep ? detail.steps.flatMap((step) => step.logs.map((log) => ({ ...log, label: step.label }))) : (selectedStep?.logs || []).map((log) => ({ ...log, label: selectedStep.label }));
  logs.sort((a, b) => a.ts - b.ts);

  return (
    <div className="animate-fade-up">
      <div className="mb-5 flex flex-col gap-4 border-b border-ink-900/[0.07] pb-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <Link to="/history" className="inline-flex items-center gap-1 text-[11px] text-ink-400 hover:text-clay-600">
                <ArrowLeft className="h-3 w-3" />
                任务历史
              </Link>
              <span className="text-[10px] text-ink-300">/</span>
              <StatusPill status={detail.status} />
              <span className="chip">{detail.channel} · {detail.tone}</span>
              <span className="chip">模型 {detail.model_mode_used || detail.model_mode_requested}</span>
              {detail.degraded_steps > 0 ? <span className="rounded-full bg-orange-50 px-2 py-1 text-[10px] text-orange-700">降级 {detail.degraded_steps} 步</span> : null}
              {detail.failed_steps > 0 ? <span className="rounded-full bg-red-50 px-2 py-1 text-[10px] text-red-700">失败 {detail.failed_steps} 步</span> : null}
            </div>
            <h1 className="font-display text-[30px] leading-tight tracking-tight text-ink-900">{detail.goal_name}</h1>
            <p className="mt-1 text-[11px] text-ink-400">
              {detail.id} · 创建于 {fmtDate(detail.created_at)} · {detail.steps.length} 个步骤 · {detail.model_mode_requested} 模式
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="btn-ghost" onClick={rerun} disabled={rerunning}>
              {rerunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
              重跑
            </button>
            <Link to={`/history?select=${detail.id}`} className="btn-ghost">
              <Scale className="h-4 w-4" />
              对比
            </Link>
            <a className="btn-ghost" href={`/api/runs/${detail.id}/export?format=json`} target="_blank" rel="noreferrer">
              <FileJson className="h-4 w-4" />
              JSON
            </a>
            <a className="btn-ghost" href={`/api/runs/${detail.id}/export?format=csv`} target="_blank" rel="noreferrer">
              <Download className="h-4 w-4" />
              CSV
            </a>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex-1">
            <div className="mb-1 flex items-center justify-between text-[10px] text-ink-400">
              <span className="inline-flex items-center gap-1">
                {running ? <Loader2 className="h-3 w-3 animate-spin text-amber-600" /> : <CheckCircle2 className="h-3 w-3 text-moss-500" />}
                {running ? "执行中，页面每 1.2s 自动刷新" : `已结束 · ${finishedSteps}/${detail.steps.length} 步有结果`}
              </span>
              <span className="font-mono">{detail.progress}%</span>
            </div>
            <ProgressBar value={detail.progress} tone={detail.status === "failed" ? "ink" : detail.status === "degraded" ? "clay" : "moss"} />
          </div>
          <Link to="/" className="btn-accent !py-2 text-[11px]">
            <Sparkles className="h-3.5 w-3.5" />
            新建任务
          </Link>
        </div>
      </div>

      {detail.error_message || detail.status === "degraded" || detail.status === "failed" ? (
        <div className={`mb-4 flex items-start gap-2.5 rounded-xl border px-4 py-3 text-sm ${detail.status === "failed" ? "border-red-200 bg-red-50/80 text-red-700" : "border-orange-200 bg-orange-50/80 text-orange-800"}`}>
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p className="font-medium">
              {detail.status === "failed"
                ? "任务失败，未生成完整结果"
                : detail.status === "degraded"
                  ? "任务降级完成，稳定性评分已扣分"
                  : "运行提示"}
            </p>
            <p className="mt-0.5 text-[11px] leading-relaxed opacity-80">
              {detail.error_message ||
                "部分非关键步骤失败后使用显式降级占位继续执行，产物中带有 _degraded 标记，未伪装成功。"}
            </p>
          </div>
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-12">
        <aside className="lg:col-span-3">
          <div className="card overflow-hidden">
            <div className="flex items-center justify-between border-b border-ink-900/[0.06] px-4 py-3">
              <div>
                <p className="eyebrow">执行时间线</p>
                <h2 className="mt-0.5 font-display text-base text-ink-900">步骤状态</h2>
              </div>
              <span className="text-[10px] text-ink-400">{finishedSteps}/{detail.steps.length}</span>
            </div>
            <div className="p-2">
              <button
                type="button"
                onClick={() => setSelectedStepId(null)}
                className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left transition ${selectedStepId === null ? "bg-ink-900 text-paper-50" : "hover:bg-paper-100"}`}
              >
                <Gauge className={`h-4 w-4 ${selectedStepId === null ? "text-clay-300" : "text-ink-400"}`} />
                <span className="flex-1 text-[12px] font-medium">任务概览</span>
                <span className="font-mono text-[10px] opacity-60">{detail.progress}%</span>
              </button>

              <div className="relative mt-1 space-y-0.5 pl-3">
                <span className="absolute bottom-3 left-[18px] top-1 w-px bg-ink-900/[0.08]" />
                {detail.steps.map((step) => {
                  const active = selectedStepId === step.id;
                  return (
                    <button
                      key={step.id}
                      type="button"
                      onClick={() => {
                        setSelectedStepId(step.id);
                        setTab("artifact");
                      }}
                      className={`relative flex w-full items-start gap-2 rounded-lg px-2 py-2 text-left transition ${active ? "bg-clay-50 ring-1 ring-clay-500/20" : "hover:bg-paper-100"}`}
                    >
                      <span className={`relative z-10 mt-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-paper-50 ${active ? "ring-2 ring-clay-500/20" : ""}`}>
                        <StepIcon status={step.status} />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-center gap-1.5">
                          <span className="text-[10px] text-ink-300">{String(step.step_index + 1).padStart(2, "0")}</span>
                          <span className={`truncate text-[12px] ${active ? "font-semibold text-clay-800" : "font-medium text-ink-700"}`}>{step.label}</span>
                          {!step.critical ? <span className="rounded bg-ink-900/[0.05] px-1 py-0.5 text-[8px] text-ink-400">非关键</span> : null}
                        </span>
                        <span className="mt-0.5 flex items-center gap-1.5 text-[9px] text-ink-400">
                          <span>{STATUS_LABELS[step.status]}</span>
                          <span>·</span>
                          <span>{fmtDuration(step.latency_ms)}</span>
                          {step.attempts > 1 ? <span className="text-amber-600">· 重试 {step.attempts - 1}</span> : null}
                          {step.degraded ? <span className="text-orange-600">· 降级</span> : null}
                        </span>
                        {step.status === "running" ? (
                          <span className="mt-1 block">
                            <ProgressBar value={step.progress} tone="clay" />
                          </span>
                        ) : null}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="border-t border-ink-900/[0.06] px-4 py-3">
              <div className="flex items-center justify-between text-[10px] text-ink-400">
                <span className="inline-flex items-center gap-1"><Clock3 className="h-3 w-3" /> 总耗时</span>
                <span className="font-mono text-ink-600">{fmtDuration(detail.total_latency_ms)}</span>
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[10px] text-ink-400">
                <span className="inline-flex items-center gap-1"><Timer className="h-3 w-3" /> Token</span>
                <span className="font-mono text-ink-600">{fmtNumber(detail.total_tokens)}</span>
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[10px] text-ink-400">
                <span className="inline-flex items-center gap-1"><Download className="h-3 w-3" /> 成本</span>
                <span className="font-mono text-ink-600">{fmtMoney(detail.total_cost)}</span>
              </div>
            </div>
          </div>

          <div className="card mt-3 p-3.5">
            <p className="eyebrow mb-2">输入快照</p>
            <div className="space-y-1.5 text-[11px]">
              <div className="flex justify-between gap-2">
                <span className="text-ink-400">用户</span>
                <span className="truncate text-right text-ink-700">{detail.input_snapshot?.user?.name_masked ?? "—"}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-ink-400">商品</span>
                <span className="truncate text-right text-ink-700">{detail.input_snapshot?.product?.title ?? "—"}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-ink-400">营销预算</span>
                <span className="text-ink-700">{fmtMoney(detail.budget)}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-ink-400">生成条数</span>
                <span className="text-ink-700">{detail.copies_count}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-ink-400">算力预算</span>
                <span className="text-ink-700">{fmtMoney(detail.compute_budget)}</span>
              </div>
            </div>
          </div>
        </aside>

        <section className="lg:col-span-6">
          <div className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-ink-900/[0.06] px-4 pt-3.5">
              <div className="flex gap-1">
                {[
                  { key: "artifact" as TabKey, label: "产物", icon: Sparkles },
                  { key: "logs" as TabKey, label: "日志", icon: Terminal },
                  { key: "input" as TabKey, label: "输入快照", icon: FileJson },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => setTab(item.key)}
                      className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-[12px] transition ${tab === item.key ? "border-clay-500 font-medium text-clay-700" : "border-transparent text-ink-400 hover:text-ink-700"}`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {item.label}
                    </button>
                  );
                })}
              </div>
              <span className="pb-2 text-[10px] text-ink-300">
                {selectedStep ? `${selectedStep.label} · ${STATUS_LABELS[selectedStep.status]}` : "任务概览"}
              </span>
            </div>

            <div className="p-4">
              {tab === "artifact" ? (
                selectedStep ? (
                  selectedStep.output && Object.keys(selectedStep.output).length ? (
                    <div>
                      <ArtifactView step={selectedStep} />
                      <StepMetaCollapse step={selectedStep} />
                    </div>
                  ) : (
                    <EmptyState
                      title={selectedStep.status === "pending" ? "该步骤尚未执行" : "暂无结构化产物"}
                      description={selectedStep.status === "failed" ? selectedStep.error : selectedStep.status === "pending" ? "等待前序步骤完成。" : "该步骤没有输出内容。"}
                    />
                  )
                ) : (
                  <Overview detail={detail} />
                )
              ) : null}

              {tab === "logs" ? (
                <div>
                  <div className="mb-2 flex items-center justify-between">
                    <p className="text-[11px] text-ink-400">
                      共 {logs.length} 条日志 · {selectedStep ? selectedStep.label : "全部步骤"}
                    </p>
                    {selectedStep ? (
                      <label className="flex cursor-pointer items-center gap-1.5 text-[10px] text-ink-400">
                        <input type="checkbox" checked={allLogs} onChange={(event) => setAllLogs(event.target.checked)} className="h-3 w-3 rounded accent-clay-500" />
                        查看全部步骤
                      </label>
                    ) : null}
                  </div>
                  <div className="max-h-[560px] overflow-y-auto rounded-xl bg-ink-900 p-3 font-mono text-[11px] leading-relaxed">
                    {logs.length === 0 ? <p className="text-paper-400">暂无日志</p> : null}
                    {logs.map((log, index) => (
                      <div key={`${log.ts}-${index}`} className="flex gap-2 border-b border-white/[0.04] py-1.5 last:border-0">
                        <span className="shrink-0 text-paper-400/50">{new Date(log.ts || Date.now()).toLocaleTimeString("zh-CN", { hour12: false })}</span>
                        <span className={`w-10 shrink-0 uppercase ${log.level === "error" ? "text-red-400" : log.level === "warn" ? "text-amber-300" : "text-emerald-300/80"}`}>{log.level}</span>
                        <span className="shrink-0 text-paper-400/50">[{log.label}]</span>
                        <span className="text-paper-200">{log.message}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {tab === "input" ? (
                <div className="space-y-3">
                  <div className="rounded-lg bg-ink-900/[0.03] px-3 py-2 text-[11px] text-ink-500">
                    {selectedStep ? "当前步骤输入快照（不含前序步骤完整产物）与最终提示词预览。" : "任务创建时的完整输入快照。"}
                  </div>
                  <pre className="json-block max-h-[520px]">
                    {JSON.stringify(selectedStep ? selectedStep.input_snapshot : detail.input_snapshot, null, 2)}
                  </pre>
                  {selectedStep ? (
                    <>
                      <p className="text-[11px] font-medium text-ink-500">提示词预览</p>
                      <pre className="json-block max-h-[260px] whitespace-pre-wrap">{selectedStep.prompt_preview || "（无）"}</pre>
                    </>
                  ) : null}
                </div>
              ) : null}
            </div>
          </div>
        </section>

        <aside className="lg:col-span-3">
          <div className="space-y-3 lg:sticky lg:top-24">
            <ScorePanel run={detail} score={score} onRecompute={recompute} recomputing={recomputing} />
          </div>
        </aside>
      </div>
    </div>
  );
}

function Overview({ detail }: { detail: RunDetail }) {
  const user = detail.input_snapshot?.user || {};
  const product = detail.input_snapshot?.product || {};
  const goal = detail.input_snapshot?.goal || {};
  const deliverables: string[] = goal.deliverables || [];
  const stepsByKey = new Map(detail.steps.map((step) => [step.agent_key, step]));
  return (
    <div className="space-y-4">
      <div className="grid gap-2 sm:grid-cols-2">
        <div className="rounded-xl border border-ink-900/[0.06] bg-paper-50/70 p-3">
          <p className="eyebrow mb-1">目标用户</p>
          <p className="text-[13px] font-medium text-ink-800">{user.name_masked || "—"}</p>
          <p className="mt-0.5 text-[10px] text-ink-400">{user.id} · {user.city} · {user.lifecycle_stage} · {user.price_band}价格带</p>
          <div className="mt-1.5 flex flex-wrap gap-1">{(user.tags || []).slice(0, 4).map((tag: string) => <span key={tag} className="tag">{tag}</span>)}</div>
        </div>
        <div className="rounded-xl border border-ink-900/[0.06] bg-paper-50/70 p-3">
          <p className="eyebrow mb-1">推广商品</p>
          <p className="text-[13px] font-medium text-ink-800">{product.title || "—"}</p>
          <p className="mt-0.5 text-[10px] text-ink-400">{product.brand} · {product.category} · {fmtMoney(product.price)}</p>
          <div className="mt-1.5 flex flex-wrap gap-1">{(product.selling_points || []).slice(0, 3).map((point: string) => <span key={point} className="tag">{point}</span>)}</div>
        </div>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between">
          <p className="text-[11px] font-medium text-ink-500">交付物覆盖（{deliverables.filter((key) => stepsByKey.get(key)?.status === "success").length}/{deliverables.length}）</p>
          <span className="text-[10px] text-ink-300">按目标模板验收</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {deliverables.map((key) => {
            const step = stepsByKey.get(key);
            const ok = step?.status === "success";
            const degraded = step?.status === "degraded";
            return (
              <span key={key} className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[10px] ${ok ? "border-moss-500/20 bg-moss-500/[0.06] text-moss-600" : degraded ? "border-orange-200 bg-orange-50 text-orange-700" : "border-red-200 bg-red-50 text-red-600"}`}>
                {ok ? <CheckCircle2 className="h-3 w-3" /> : degraded ? <AlertTriangle className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
                {step?.label || key}
              </span>
            );
          })}
        </div>
      </div>

      <div>
        <p className="mb-2 text-[11px] font-medium text-ink-500">执行结果</p>
        <div className="overflow-hidden rounded-xl border border-ink-900/[0.06]">
          {detail.steps.map((step) => (
            <div key={step.id} className="flex items-center gap-2 border-b border-ink-900/[0.05] px-3 py-2 text-[11px] last:border-0">
              <span className="text-[10px] text-ink-300">{String(step.step_index + 1).padStart(2, "0")}</span>
              <StepIcon status={step.status} />
              <span className="min-w-0 flex-1 truncate text-ink-600">{step.label}</span>
              <Pill status={step.status} />
              <span className="w-14 text-right font-mono text-ink-400">{fmtDuration(step.latency_ms)}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl bg-ink-900/[0.03] px-3 py-2.5 text-[10px] leading-relaxed text-ink-400">
        本页所有分数均由评分引擎计算：{detail.scorecard?.explanation ?? "评分尚未生成"}。可在右侧查看公式、输入值与扣分原因，或调整权重后重算。
      </div>
    </div>
  );
}
