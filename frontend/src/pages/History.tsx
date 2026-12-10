import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Download,
  FileJson,
  Filter,
  Loader2,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  X,
} from "lucide-react";
import type { GoalTemplate, TaskRun } from "../types";
import { api, errorMessage } from "../api/client";
import { fmtDate, fmtDuration, fmtMoney } from "../lib/utils";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorBanner, Spinner, StatusPill } from "../components/ui";
import { useToast } from "../components/Toast";

const STATUS_FILTERS = [
  { value: "", label: "全部状态" },
  { value: "success", label: "成功" },
  { value: "degraded", label: "降级完成" },
  { value: "failed", label: "失败" },
  { value: "running", label: "执行中" },
];

export function HistoryPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const preselected = searchParams.get("select");
  const [runs, setRuns] = useState<TaskRun[]>([]);
  const [goals, setGoals] = useState<GoalTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [goalKey, setGoalKey] = useState("");
  const [selected, setSelected] = useState<string[]>(preselected ? [preselected] : []);
  const [rerunningId, setRerunningId] = useState<string | null>(null);

  const load = async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const [runResponse, goalResponse] = await Promise.all([
        api.runs({ limit: 100, status: status || undefined, goal_key: goalKey || undefined, q: q || undefined }),
        goals.length ? Promise.resolve(goals) : api.goals(),
      ]);
      setRuns(runResponse.items);
      if (!goals.length) setGoals(goalResponse);
      setError("");
      if (preselected) {
        setSelected((prev) => (prev.includes(preselected) ? prev : [preselected, ...prev].slice(0, 2)));
      }
    } catch (exception) {
      if (!silent) setError(errorMessage(exception));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, goalKey]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(true), 320);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const selectedRuns = useMemo(() => selected.map((id) => runs.find((run) => run.id === id)).filter(Boolean) as TaskRun[], [selected, runs]);

  const toggleSelected = (id: string) => {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const rerun = async (run: TaskRun) => {
    setRerunningId(run.id);
    try {
      const created = await api.rerun(run.id);
      toast("已创建重跑任务，正在进入详情");
      navigate(`/runs/${created.id}`);
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setRerunningId(null);
    }
  };

  const compare = () => {
    if (selectedRuns.length !== 2) return;
    setSearchParams({});
    navigate(`/compare?base=${selectedRuns[0].id}&target=${selectedRuns[1].id}`);
  };

  return (
    <div className="animate-fade-up pb-20">
      <PageHeader
        eyebrow="History / 任务历史"
        title="每一次运行，都可追溯与对比"
        description="筛选状态与目标、查看评分、重跑、导出 JSON/CSV，或勾选两次运行进行指标对比。"
        actions={
          <>
            <button type="button" className="btn-ghost" onClick={() => void load()}>
              <RefreshCw className="h-4 w-4" />
              刷新
            </button>
            <Link to="/" className="btn-primary">
              新建任务
            </Link>
          </>
        }
      />

      {error ? <ErrorBanner message={error} onRetry={() => void load()} /> : null}
      {preselected ? (
        <div className="mb-4 flex items-center justify-between gap-2 rounded-xl border border-clay-200 bg-clay-50/60 px-4 py-2.5 text-[11px] text-clay-800">
          <span>已从运行详情预选当前任务，请再勾选一次运行进行对比。</span>
          <button type="button" className="inline-flex items-center gap-1 text-clay-600 hover:underline" onClick={() => { setSearchParams({}); setSelected([]); }}>
            <X className="h-3 w-3" /> 清除
          </button>
        </div>
      ) : null}

      <div className="card mb-4 p-3.5">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-300" />
            <input className="input pl-9" placeholder="搜索运行 ID、目标、渠道、语气…" value={q} onChange={(event) => setQ(event.target.value)} />
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {STATUS_FILTERS.map((item) => (
              <button
                key={item.value || "all"}
                type="button"
                onClick={() => setStatus(item.value)}
                className={`rounded-full border px-2.5 py-1 text-[11px] transition ${status === item.value ? "border-ink-900 bg-ink-900 text-paper-50" : "border-ink-900/10 bg-white/60 text-ink-500 hover:border-clay-300"}`}
              >
                {item.label}
              </button>
            ))}
            <span className="mx-1 h-4 w-px bg-ink-900/10" />
            <div className="relative">
              <Filter className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-300" />
              <select className="input !w-auto !py-1.5 pl-8 text-[11px]" value={goalKey} onChange={(event) => setGoalKey(event.target.value)} aria-label="按工作目的筛选">
                <option value="">全部工作目的</option>
                {goals.map((goal) => (
                  <option key={goal.key} value={goal.key}>{goal.name}</option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="card p-6"><Spinner label="加载任务历史…" /></div>
      ) : runs.length === 0 ? (
        <EmptyState
          title="暂无符合条件的运行"
          description="清除筛选条件，或从工作台发起第一个任务。"
          action={<Link to="/" className="btn-primary">去工作台</Link>}
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="data-table w-full min-w-[980px] text-left text-[12px]">
              <thead>
                <tr className="bg-paper-100/60">
                  <th className="w-10 px-3 py-2.5" />
                  <th className="table-head px-3 py-2.5">状态</th>
                  <th className="table-head px-3 py-2.5">工作目的</th>
                  <th className="table-head px-3 py-2.5">用户 / 商品</th>
                  <th className="table-head px-3 py-2.5">渠道</th>
                  <th className="table-head px-3 py-2.5">评分</th>
                  <th className="table-head px-3 py-2.5">时延 / 成本</th>
                  <th className="table-head px-3 py-2.5">时间</th>
                  <th className="table-head px-3 py-2.5 text-right">操作</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => {
                  const active = selected.includes(run.id);
                  return (
                    <tr key={run.id} className={active ? "bg-clay-50/50" : undefined}>
                      <td className="px-3 py-3">
                        <input
                          type="checkbox"
                          checked={active}
                          onChange={() => toggleSelected(run.id)}
                          className="h-3.5 w-3.5 rounded border-ink-300 accent-clay-500"
                          aria-label={`选择运行 ${run.id}`}
                        />
                      </td>
                      <td className="px-3 py-3"><StatusPill status={run.status} /></td>
                      <td className="px-3 py-3">
                        <Link to={`/runs/${run.id}`} className="font-medium text-ink-800 hover:text-clay-700">{run.goal_name}</Link>
                        <p className="mt-0.5 font-mono text-[9px] text-ink-300">{run.id}</p>
                      </td>
                      <td className="px-3 py-3">
                        <p className="text-ink-600">{run.input_snapshot?.user?.name_masked ?? "—"}</p>
                        <p className="mt-0.5 line-clamp-1 text-[10px] text-ink-400">{run.input_snapshot?.product?.title ?? "—"}</p>
                      </td>
                      <td className="px-3 py-3 text-ink-500">
                        {run.channel}
                        <p className="text-[10px] text-ink-300">{run.tone}</p>
                      </td>
                      <td className="px-3 py-3">
                        <span className="font-display text-lg text-ink-900">{run.score_total?.toFixed(1) ?? "—"}</span>
                        <span className="ml-1 text-[10px] text-ink-300">/ 100</span>
                      </td>
                      <td className="px-3 py-3 text-[11px] text-ink-500">
                        {fmtDuration(run.total_latency_ms)}
                        <p className="text-[10px] text-ink-300">{fmtMoney(run.total_cost)}</p>
                      </td>
                      <td className="px-3 py-3 text-[11px] text-ink-500">{fmtDate(run.created_at)}</td>
                      <td className="px-3 py-3">
                        <div className="flex items-center justify-end gap-1">
                          <Link to={`/runs/${run.id}`} className="rounded-md px-1.5 py-1 text-[10px] text-ink-500 hover:bg-ink-900/5 hover:text-clay-700">查看</Link>
                          <button type="button" className="rounded-md px-1.5 py-1 text-[10px] text-ink-500 hover:bg-ink-900/5 hover:text-clay-700" onClick={() => void rerun(run)} disabled={rerunningId === run.id}>
                            {rerunningId === run.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <RotateCcw className="h-3 w-3" />}
                          </button>
                          <a className="rounded-md p-1 text-ink-400 hover:bg-ink-900/5 hover:text-ink-700" href={`/api/runs/${run.id}/export?format=json`} target="_blank" rel="noreferrer" title="导出 JSON">
                            <FileJson className="h-3.5 w-3.5" />
                          </a>
                          <a className="rounded-md p-1 text-ink-400 hover:bg-ink-900/5 hover:text-ink-700" href={`/api/runs/${run.id}/export?format=csv`} target="_blank" rel="noreferrer" title="导出 CSV">
                            <Download className="h-3.5 w-3.5" />
                          </a>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-ink-900/[0.06] px-4 py-2.5 text-[10px] text-ink-400">
            <span>共 {runs.length} 条运行 · 勾选两次运行后可对比</span>
            <button type="button" onClick={() => setSelected([])} className="hover:text-clay-600" disabled={selected.length === 0}>清除选择</button>
          </div>
        </div>
      )}

      {selected.length > 0 ? (
        <div className="fixed inset-x-0 bottom-0 z-30 border-t border-ink-900/10 bg-paper-50/95 shadow-[0_-12px_32px_-24px_rgba(20,26,34,0.5)] backdrop-blur-md lg:left-[248px]">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3 px-4 py-3 sm:px-6 lg:px-8">
            <Scale className="h-4 w-4 text-clay-500" />
            <div className="flex flex-1 flex-wrap items-center gap-2 text-[11px]">
              {selectedRuns.map((run, index) => (
                <span key={run.id} className="inline-flex max-w-full items-center gap-1.5 rounded-full border border-ink-900/10 bg-white px-2.5 py-1">
                  <span className="text-[9px] text-ink-300">{index === 0 ? "基准" : "对比"}</span>
                  <span className="max-w-[160px] truncate text-ink-700">{run.goal_name}</span>
                  <span className="font-mono text-ink-400">{run.score_total?.toFixed(1) ?? "—"}</span>
                  <button type="button" onClick={() => toggleSelected(run.id)} aria-label="移除"><X className="h-3 w-3 text-ink-300" /></button>
                </span>
              ))}
              {selected.length === 1 ? <span className="text-ink-400">再勾选一次运行（{`最多 2 个`}）</span> : null}
            </div>
            <button type="button" className="btn-subtle !py-2 text-[11px]" onClick={() => setSelected([])}>清除</button>
            <button type="button" className="btn-primary !py-2 text-[11px]" disabled={selectedRuns.length !== 2} onClick={compare}>
              开始对比
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
