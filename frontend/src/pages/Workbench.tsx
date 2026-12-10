import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  Bot,
  Check,
  ChevronRight,
  CircleDollarSign,
  Clock3,
  FileJson,
  HeartHandshake,
  LayoutTemplate,
  Loader2,
  Plus,
  Rocket,
  Search,
  Settings2,
  Sparkles,
  Tag,
  Trash2,
  Users,
  Video,
  Wand2,
} from "lucide-react";
import type { AgentDefinition, GoalTemplate, PipelineStep, Product, Settings, TaskRun, UserProfile, Weights } from "../types";
import { CHANNELS, LIFECYCLES, TONES, fmtDuration, fmtMoney, initials, normalizeWeights, prettyJson } from "../lib/utils";
import { api, errorMessage } from "../api/client";
import { useMeta } from "../lib/meta";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorBanner, Modal, Spinner, StatusPill } from "../components/ui";
import { WeightEditor } from "../components/WeightEditor";
import { useToast } from "../components/Toast";

const GOAL_ICONS: Record<string, typeof Rocket> = {
  rocket: Rocket,
  heart: HeartHandshake,
  tag: Tag,
  layout: LayoutTemplate,
  video: Video,
  users: Users,
  wand: Wand2,
};

const USER_JSON_SAMPLE = {
  name: "测试用户",
  gender: "女",
  age: 29,
  city: "上海",
  city_tier: "一线",
  lifecycle_stage: "活跃",
  preferred_categories: ["美妆护肤"],
  price_band: "中",
  activity_score: 72,
  orders_count: 3,
  total_spend: 1580,
  avg_order_value: 526,
  last_active_days: 3,
  tags: ["成分党", "通勤白领"],
  behavior_summary: "近 30 天有浏览与加购行为。",
  consent_marketing: true,
};

const PRODUCT_JSON_SAMPLE = {
  title: "测试新品精华",
  brand: "示例",
  category: "美妆护肤",
  sub_category: "精华",
  price: 199,
  original_price: 259,
  cost: 70,
  stock: 200,
  rating: 4.8,
  review_count: 120,
  selling_points: ["温和配方", "可验证成分", "真实用户反馈"],
  attributes: { 规格: "30ml" },
  target_audience: ["成分党", "通勤白领"],
  comment_summary: "好评集中在肤感，差评主要提到包装。",
};

function goalIcon(icon: string) {
  const Icon = GOAL_ICONS[icon] || Sparkles;
  return <Icon className="h-4 w-4" />;
}

export function Workbench() {
  const navigate = useNavigate();
  const toast = useToast();
  const meta = useMeta();
  const [goals, setGoals] = useState<GoalTemplate[]>([]);
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [recent, setRecent] = useState<TaskRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [goalKey, setGoalKey] = useState("new_launch");
  const [userId, setUserId] = useState("u001");
  const [productId, setProductId] = useState("p001");
  const [channel, setChannel] = useState("小红书");
  const [tone, setTone] = useState("真诚种草");
  const [budget, setBudget] = useState(5000);
  const [computeBudget, setComputeBudget] = useState(0.05);
  const [copies, setCopies] = useState(5);
  const [weights, setWeights] = useState<Weights>(normalizeWeights({}));
  const [pipeline, setPipeline] = useState<PipelineStep[]>([]);
  const [starting, setStarting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  const [selectOpen, setSelectOpen] = useState<null | "user" | "product">(null);
  const [search, setSearch] = useState("");
  const [agentPickerOpen, setAgentPickerOpen] = useState(false);
  const [agentSearch, setAgentSearch] = useState("");
  const [importKind, setImportKind] = useState<null | "user" | "product">(null);
  const [importText, setImportText] = useState("");
  const [importBusy, setImportBusy] = useState(false);
  const [importResult, setImportResult] = useState<string>("");
  const [customGoalOpen, setCustomGoalOpen] = useState(false);
  const [customGoalName, setCustomGoalName] = useState("");
  const [customGoalDesc, setCustomGoalDesc] = useState("");
  const [customGoalBusy, setCustomGoalBusy] = useState(false);

  const goal = goals.find((item) => item.key === goalKey) ?? goals[0];
  const user = users.find((item) => item.id === userId) ?? null;
  const product = products.find((item) => item.id === productId) ?? null;

  const loadCatalog = async () => {
    const [userResponse, productResponse, runResponse] = await Promise.all([
      api.users({ limit: 100 }),
      api.products({ limit: 100 }),
      api.runs({ limit: 4 }),
    ]);
    setUsers(userResponse.items);
    setProducts(productResponse.items);
    setRecent(runResponse.items);
    if (!userResponse.items.some((item) => item.id === userId) && userResponse.items[0]) {
      setUserId(userResponse.items[0].id);
    }
    if (!productResponse.items.some((item) => item.id === productId) && productResponse.items[0]) {
      setProductId(productResponse.items[0].id);
    }
  };

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const [goalResponse, agentResponse] = await Promise.all([api.goals(), api.agents()]);
        if (!mounted) return;
        setGoals(goalResponse);
        setAgents(agentResponse);
        await loadCatalog();
        if (!mounted) return;
        const preferred = goalResponse.find((item) => item.key === "new_launch") ?? goalResponse[0];
        if (preferred) setGoalKey(preferred.key);
      } catch (exception) {
        if (mounted) setError(errorMessage(exception));
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (meta.settings) {
      setBudget((prev) => (prev === 5000 ? Number(meta.settings!.default_budget) : prev));
      setComputeBudget((prev) => (prev === 0.05 ? Number(meta.settings!.default_compute_budget) : prev));
    }
  }, [meta.settings]);

  useEffect(() => {
    if (!goal) return;
    setPipeline(
      (goal.default_pipeline || []).map((step) => ({
        agent_key: step.agent_key,
        label: step.label,
        critical: step.critical ?? true,
        timeout_seconds: step.timeout_seconds,
        max_retries: step.max_retries,
      })),
    );
    setWeights(normalizeWeights(goal.weight_template));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [goal?.key]);

  const filteredUsers = useMemo(() => {
    const key = search.trim().toLowerCase();
    if (!key) return users;
    return users.filter((item) =>
      [item.name_masked, item.city, item.city_tier, item.lifecycle_stage, item.price_band, ...(item.tags || []), ...(item.preferred_categories || [])]
        .join(" ")
        .toLowerCase()
        .includes(key),
    );
  }, [users, search]);

  const filteredProducts = useMemo(() => {
    const key = search.trim().toLowerCase();
    if (!key) return products;
    return products.filter((item) =>
      [item.title, item.brand, item.category, item.sub_category, ...(item.selling_points || []), ...(item.target_audience || [])]
        .join(" ")
        .toLowerCase()
        .includes(key),
    );
  }, [products, search]);

  const addableAgents = useMemo(() => {
    const key = agentSearch.trim().toLowerCase();
    return agents.filter((agent) => {
      if (!agent.enabled) return false;
      if (pipeline.some((step) => step.agent_key === agent.key)) return false;
      if (!key) return true;
      return [agent.name, agent.key, agent.category, agent.description].join(" ").toLowerCase().includes(key);
    });
  }, [agents, pipeline, agentSearch]);

  const agentByKey = useMemo(() => new Map(agents.map((agent) => [agent.key, agent])), [agents]);

  const totalWeight = Object.values(weights).reduce((sum, value) => sum + Number(value || 0), 0);

  const openSelector = (kind: "user" | "product") => {
    setSearch("");
    setSelectOpen(kind);
  };

  const startRun = async () => {
    setSubmitError("");
    if (!goal) {
      setSubmitError("请选择工作目的");
      return;
    }
    if (!user || !product) {
      setSubmitError("请选择用户与商品");
      return;
    }
    if (pipeline.length === 0) {
      setSubmitError("流水线不能为空");
      return;
    }
    setStarting(true);
    try {
      const run = await api.createRun({
        goal_key: goal.key,
        user_id: user.id,
        product_id: product.id,
        channel,
        tone,
        budget: Number(budget),
        compute_budget: Number(computeBudget),
        copies_count: Number(copies),
        pipeline: pipeline.map((step) => ({
          agent_key: step.agent_key,
          label: step.label,
          critical: step.critical ?? true,
          timeout_seconds: step.timeout_seconds,
          max_retries: step.max_retries,
        })),
        weights,
      });
      toast("任务已创建，正在进入运行详情");
      navigate(`/runs/${run.id}`);
    } catch (exception) {
      setSubmitError(errorMessage(exception));
    } finally {
      setStarting(false);
    }
  };

  const saveCustomGoal = async () => {
    if (!customGoalName.trim()) {
      toast("请填写自定义目的名称", "error");
      return;
    }
    setCustomGoalBusy(true);
    try {
      const created = await api.createGoal({
        name: customGoalName.trim(),
        description: customGoalDesc,
        purpose: customGoalDesc || customGoalName,
        default_pipeline: pipeline,
        deliverables: Array.from(new Set(pipeline.map((step) => step.agent_key))),
        weight_template: weights,
        required_inputs: ["user_id", "product_id"],
      });
      const refreshed = await api.goals();
      setGoals(refreshed);
      setGoalKey(created.key);
      setCustomGoalOpen(false);
      setCustomGoalName("");
      setCustomGoalDesc("");
      toast("自定义工作目的已保存");
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setCustomGoalBusy(false);
    }
  };

  const openImport = (kind: "user" | "product") => {
    setImportKind(kind);
    setImportText(prettyJson(kind === "user" ? USER_JSON_SAMPLE : PRODUCT_JSON_SAMPLE));
    setImportResult("");
  };

  const runImport = async (dryRun: boolean) => {
    if (!importKind) return;
    setImportBusy(true);
    setImportResult("");
    try {
      const parsed = JSON.parse(importText);
      if (Array.isArray(parsed)) {
        const result = await (importKind === "user"
          ? api.importUsers(parsed as Array<Record<string, unknown>>, dryRun)
          : api.importProducts(parsed as Array<Record<string, unknown>>, dryRun));
        setImportResult(
          `${dryRun ? "校验" : "导入"}完成：成功 ${result.imported} 条，跳过 ${result.skipped} 条。${
            result.errors.length ? `\n${result.errors.join("\n")}` : ""
          }`,
        );
        if (!dryRun) {
          await loadCatalog();
          toast(`已导入 ${result.imported} 条${importKind === "user" ? "用户" : "商品"}，请在列表中选择`);
        }
      } else if (typeof parsed === "object" && parsed !== null) {
        if (dryRun) {
          const result = await (importKind === "user" ? api.importUsers([parsed], true) : api.importProducts([parsed], true));
          setImportResult(`校验通过：${result.imported} 条可用。`);
        } else {
          const created = await (importKind === "user" ? api.createUser(parsed) : api.createProduct(parsed));
          await loadCatalog();
          if (importKind === "user") setUserId(created.id);
          else setProductId(created.id);
          setImportKind(null);
          toast("JSON 已创建并自动选中");
        }
      } else {
        throw new Error("JSON 顶层必须是对象或数组");
      }
    } catch (exception) {
      setImportResult(errorMessage(exception));
    } finally {
      setImportBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="card p-6">
        <Spinner label="正在加载工作台…" />
      </div>
    );
  }

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Workbench / 工作台"
        title="今天，想让 AI 帮你卖什么？"
        description="选择工作目的、用户与商品，配置渠道与流水线。每个步骤、产物与评分都会留痕，可导出、可复算。"
        actions={
          <>
            <Link to="/history" className="btn-ghost">
              <Clock3 className="h-4 w-4" />
              任务历史
            </Link>
            <button type="button" className="btn-primary" onClick={startRun} disabled={starting}>
              {starting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {starting ? "创建中…" : "启动任务"}
            </button>
          </>
        }
      />

      {error ? <ErrorBanner message={error} onRetry={() => window.location.reload()} /> : null}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="space-y-6">
          <section>
            <div className="mb-3 flex items-end justify-between">
              <div>
                <p className="eyebrow">01 · 工作目的</p>
                <h2 className="section-title mt-1">这次要完成什么？</h2>
              </div>
              <span className="text-[11px] text-ink-400">{goals.length} 个模板</span>
            </div>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {goals.map((item) => {
                const active = item.key === goalKey;
                const Icon = GOAL_ICONS[item.icon] || Sparkles;
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => setGoalKey(item.key)}
                    className={`group relative overflow-hidden rounded-xl border p-3.5 text-left transition-all duration-200 ${
                      active
                        ? "border-ink-900 bg-ink-900 text-paper-50 shadow-lift"
                        : "border-ink-900/[0.07] bg-white/70 text-ink-800 hover:-translate-y-0.5 hover:border-clay-300 hover:shadow-card"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className={`flex h-8 w-8 items-center justify-center rounded-lg ${active ? "bg-clay-500 text-white" : "bg-clay-50 text-clay-600"}`}>
                        <Icon className="h-4 w-4" />
                      </span>
                      {active ? <Check className="h-4 w-4 text-clay-300" /> : <span className="text-[10px] text-ink-300">{item.default_pipeline.length} 步</span>}
                    </div>
                    <p className={`mt-2.5 text-[13px] font-semibold ${active ? "text-paper-50" : "text-ink-800"}`}>{item.name}</p>
                    <p className={`mt-1 line-clamp-2 text-[11px] leading-relaxed ${active ? "text-paper-300/70" : "text-ink-400"}`}>{item.description}</p>
                  </button>
                );
              })}
            </div>
            {goal ? <p className="mt-2.5 text-[11px] leading-relaxed text-ink-400">目标说明：{goal.purpose}</p> : null}
          </section>

          <section>
            <div className="mb-3 flex items-end justify-between">
              <div>
                <p className="eyebrow">02 · 用户与商品</p>
                <h2 className="section-title mt-1">把谁，卖给谁？</h2>
              </div>
              <div className="flex gap-2">
                <button type="button" className="text-[11px] text-ink-400 hover:text-clay-600" onClick={() => openImport("user")}>
                  <FileJson className="mr-1 inline h-3.5 w-3.5" />
                  粘贴用户 JSON
                </button>
                <button type="button" className="text-[11px] text-ink-400 hover:text-clay-600" onClick={() => openImport("product")}>
                  <FileJson className="mr-1 inline h-3.5 w-3.5" />
                  粘贴商品 JSON
                </button>
              </div>
            </div>
            <div className="grid gap-3 lg:grid-cols-2">
              <div className="card p-4">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink-400">目标用户</p>
                  <button type="button" className="text-[11px] text-clay-600 hover:underline" onClick={() => openSelector("user")}>
                    更换
                  </button>
                </div>
                {user ? (
                  <div className="mt-3">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ink-900 font-display text-lg text-paper-50">
                        {initials(user.name_masked)}
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <p className="truncate text-sm font-semibold text-ink-900">{user.name_masked}</p>
                          <span className="tag">{user.lifecycle_stage}</span>
                          {!user.consent_marketing ? <span className="rounded bg-red-50 px-1.5 py-0.5 text-[9px] text-red-600">未授权触达</span> : null}
                        </div>
                        <p className="mt-0.5 text-[11px] text-ink-400">
                          {user.id} · {user.gender} · {user.age} 岁 · {user.city}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-display text-xl text-ink-900">{user.activity_score}</p>
                        <p className="text-[9px] text-ink-400">活跃度</p>
                      </div>
                    </div>
                    <p className="mt-2.5 line-clamp-2 text-[11px] leading-relaxed text-ink-500">{user.behavior_summary}</p>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {user.tags.slice(0, 4).map((tag) => (
                        <span key={tag} className="tag">{tag}</span>
                      ))}
                      <span className="tag">{user.price_band}价格带</span>
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-2 border-t border-ink-900/[0.06] pt-2.5 text-center">
                      <div>
                        <p className="font-display text-base text-ink-900">{user.orders_count}</p>
                        <p className="text-[9px] text-ink-400">历史订单</p>
                      </div>
                      <div>
                        <p className="font-display text-base text-ink-900">{fmtMoney(user.avg_order_value)}</p>
                        <p className="text-[9px] text-ink-400">客单价</p>
                      </div>
                      <div>
                        <p className="font-display text-base text-ink-900">{user.last_active_days}d</p>
                        <p className="text-[9px] text-ink-400">最近活跃</p>
                      </div>
                    </div>
                  </div>
                ) : (
                  <EmptyState title="尚未选择用户" description="从 30 个中文种子画像中选择，或粘贴 JSON 创建。" />
                )}
              </div>

              <div className="card p-4">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink-400">推广商品</p>
                  <button type="button" className="text-[11px] text-clay-600 hover:underline" onClick={() => openSelector("product")}>
                    更换
                  </button>
                </div>
                {product ? (
                  <div className="mt-3">
                    <div className="flex items-start gap-3">
                      <div className="h-11 w-1.5 shrink-0 rounded-full" style={{ backgroundColor: product.accent || "#C9502C" }} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-ink-900">{product.title}</p>
                        <p className="mt-0.5 text-[11px] text-ink-400">
                          {product.brand} · {product.category} / {product.sub_category}
                        </p>
                        <div className="mt-1.5 flex items-baseline gap-2">
                          <span className="font-display text-xl text-clay-600">{fmtMoney(product.price)}</span>
                          <span className="text-[10px] text-ink-300 line-through">{fmtMoney(product.original_price)}</span>
                          <span className="text-[10px] text-ink-400">库存 {product.stock}</span>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-display text-lg text-ink-900">{product.rating}</p>
                        <p className="text-[9px] text-ink-400">评分 · {product.review_count} 评价</p>
                      </div>
                    </div>
                    <p className="mt-2.5 line-clamp-2 text-[11px] leading-relaxed text-ink-500">{product.comment_summary}</p>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {product.selling_points.slice(0, 4).map((point) => (
                        <span key={point} className="tag">{point}</span>
                      ))}
                    </div>
                  </div>
                ) : (
                  <EmptyState title="尚未选择商品" description="从 20 个种子商品中选择，或粘贴 JSON 创建。" />
                )}
              </div>
            </div>
          </section>

          <section className="card p-4">
            <div className="mb-3 flex items-end justify-between">
              <div>
                <p className="eyebrow">03 · 任务参数</p>
                <h2 className="section-title mt-1">渠道、语气与预算</h2>
              </div>
              <Settings2 className="h-4 w-4 text-ink-300" />
            </div>
            <div className="grid gap-4 lg:grid-cols-2">
              <div>
                <span className="label">投放渠道</span>
                <div className="flex flex-wrap gap-1.5">
                  {CHANNELS.map((item) => (
                    <button
                      key={item}
                      type="button"
                      onClick={() => setChannel(item)}
                      className={`rounded-lg border px-2.5 py-1.5 text-[11px] transition ${
                        channel === item ? "border-ink-900 bg-ink-900 text-paper-50" : "border-ink-900/10 bg-white/60 text-ink-500 hover:border-clay-300"
                      }`}
                    >
                      {item}
                    </button>
                  ))}
                </div>
                <span className="label mt-4">语气风格</span>
                <div className="flex flex-wrap gap-1.5">
                  {TONES.map((item) => (
                    <button
                      key={item}
                      type="button"
                      onClick={() => setTone(item)}
                      className={`rounded-lg border px-2.5 py-1.5 text-[11px] transition ${
                        tone === item ? "border-clay-500 bg-clay-500 text-white" : "border-ink-900/10 bg-white/60 text-ink-500 hover:border-clay-300"
                      }`}
                    >
                      {item}
                    </button>
                  ))}
                </div>
              </div>
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="label" htmlFor="budget">营销预算（元）</label>
                    <input id="budget" type="number" min={0} className="input" value={budget} onChange={(event) => setBudget(Number(event.target.value))} />
                  </div>
                  <div>
                    <label className="label" htmlFor="compute-budget">算力预算（元）</label>
                    <input id="compute-budget" type="number" min={0} step={0.01} className="input" value={computeBudget} onChange={(event) => setComputeBudget(Number(event.target.value))} />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between">
                    <label className="label !mb-0" htmlFor="copies">生成条数</label>
                    <span className="font-display text-base text-ink-900">{copies}</span>
                  </div>
                  <input id="copies" type="range" min={1} max={12} value={copies} onChange={(event) => setCopies(Number(event.target.value))} className="mt-2 h-1.5 w-full cursor-pointer appearance-none rounded-full bg-ink-900/10 accent-clay-500" />
                  <p className="mt-1.5 text-[10px] text-ink-400">条数影响多样性评分与成本控制，建议 4–6 条。</p>
                </div>
                <div className="rounded-lg bg-ink-900/[0.03] px-3 py-2 text-[10px] leading-relaxed text-ink-400">
                  营销预算用于优惠策略与活动分配；算力预算用于模型成本评分。两者独立计算。
                </div>
              </div>
            </div>
          </section>

          <section>
            <div className="mb-3 flex items-end justify-between">
              <div>
                <p className="eyebrow">04 · 流水线</p>
                <h2 className="section-title mt-1">智能体编排</h2>
              </div>
              <div className="flex items-center gap-2">
                <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => setCustomGoalOpen(true)}>
                  存为自定义目的
                </button>
                <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => setAgentPickerOpen(true)}>
                  <Plus className="h-3.5 w-3.5" />
                  添加智能体
                </button>
              </div>
            </div>
            <div className="card overflow-hidden">
              {pipeline.length === 0 ? (
                <EmptyState title="流水线为空" description="添加至少一个智能体后才能启动任务。" action={<button type="button" className="btn-primary" onClick={() => setAgentPickerOpen(true)}>添加智能体</button>} />
              ) : (
                <div className="divide-y divide-ink-900/[0.06]">
                  {pipeline.map((step, index) => {
                    const agent = agentByKey.get(step.agent_key);
                    return (
                      <div key={`${step.agent_key}-${index}`} className="flex items-center gap-3 px-4 py-3">
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-ink-900/[0.05] text-[10px] font-medium text-ink-500">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <p className="truncate text-[12px] font-medium text-ink-800">{step.label || agent?.name || step.agent_key}</p>
                            <span className="tag">{agent?.category ?? "自定义"}</span>
                            <span className="font-mono text-[9px] text-ink-300">{step.agent_key}</span>
                            {agent && agent.simulate_failure !== "none" ? (
                              <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[9px] text-amber-700">故障注入：{agent?.simulate_failure}</span>
                            ) : null}
                          </div>
                          <p className="mt-0.5 text-[10px] text-ink-400">
                            v{agent?.version ?? 1} · 超时 {step.timeout_seconds ?? agent?.timeout_seconds ?? 20}s · 重试 {step.max_retries ?? agent?.max_retries ?? 1}
                          </p>
                        </div>
                        <label className="flex cursor-pointer items-center gap-1.5 text-[10px] text-ink-500">
                          <input
                            type="checkbox"
                            checked={step.critical ?? true}
                            onChange={(event) =>
                              setPipeline((prev) => prev.map((item, itemIndex) => (itemIndex === index ? { ...item, critical: event.target.checked } : item)))
                            }
                            className="h-3 w-3 rounded border-ink-300 accent-clay-500"
                          />
                          关键步骤
                        </label>
                        <div className="flex items-center gap-0.5">
                          <button type="button" aria-label="上移" disabled={index === 0} className="rounded p-1 text-ink-300 hover:bg-ink-900/5 hover:text-ink-600 disabled:opacity-30" onClick={() => setPipeline((prev) => { const next = [...prev]; [next[index - 1], next[index]] = [next[index], next[index - 1]]; return next; })}>
                            <ArrowUp className="h-3.5 w-3.5" />
                          </button>
                          <button type="button" aria-label="下移" disabled={index === pipeline.length - 1} className="rounded p-1 text-ink-300 hover:bg-ink-900/5 hover:text-ink-600 disabled:opacity-30" onClick={() => setPipeline((prev) => { const next = [...prev]; [next[index + 1], next[index]] = [next[index], next[index + 1]]; return next; })}>
                            <ArrowDown className="h-3.5 w-3.5" />
                          </button>
                          <button type="button" aria-label="移除" className="rounded p-1 text-ink-300 hover:bg-red-50 hover:text-red-600" onClick={() => setPipeline((prev) => prev.filter((_, itemIndex) => itemIndex !== index))}>
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </section>

          <section className="card p-4">
            <div className="mb-3 flex items-end justify-between">
              <div>
                <p className="eyebrow">05 · 评分权重</p>
                <h2 className="section-title mt-1">总分怎么算</h2>
              </div>
              <span className="chip">合计 {(totalWeight * 100).toFixed(1)}%</span>
            </div>
            <WeightEditor weights={weights} onChange={setWeights} />
            <p className="mt-3 text-[10px] leading-relaxed text-ink-400">
              默认权重来自当前工作目的模板；启动后仍可在运行详情页调整并重算总分。权重会归一化，原始指标分不会改变。
            </p>
          </section>

          {recent.length > 0 ? (
            <section>
              <div className="mb-3 flex items-center justify-between">
                <p className="eyebrow">最近运行</p>
                <Link to="/history" className="text-[11px] text-clay-600 hover:underline">
                  查看全部 <ArrowRight className="inline h-3 w-3" />
                </Link>
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {recent.slice(0, 4).map((run) => (
                  <Link key={run.id} to={`/runs/${run.id}`} className="card group flex items-center gap-3 p-3 transition hover:border-clay-300">
                    <StatusPill status={run.status} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[12px] font-medium text-ink-700 group-hover:text-clay-700">{run.goal_name}</p>
                      <p className="text-[10px] text-ink-400">{run.channel} · {fmtDuration(run.total_latency_ms)} · {fmtMoney(run.total_cost)}</p>
                    </div>
                    <span className="font-display text-xl text-ink-900">{run.score_total?.toFixed(1) ?? "—"}</span>
                  </Link>
                ))}
              </div>
            </section>
          ) : null}
        </div>

        <aside className="space-y-4 xl:sticky xl:top-24 xl:self-start">
          <div className="card overflow-hidden">
            <div className="border-b border-ink-900/[0.06] bg-ink-900 px-4 py-4 text-paper-50">
              <p className="text-[10px] uppercase tracking-[0.18em] text-paper-400/60">任务预览</p>
              <h3 className="mt-1 font-display text-xl">{goal?.name ?? "选择工作目的"}</h3>
              <p className="mt-1 text-[11px] text-paper-300/70">{goal?.description ?? "请选择目标以载入默认流水线"}</p>
            </div>
            <div className="space-y-3 px-4 py-4 text-[11px]">
              <div className="flex items-center justify-between">
                <span className="text-ink-400">目标用户</span>
                <span className="max-w-[62%] truncate text-right font-medium text-ink-700">{user?.name_masked ?? "未选择"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">商品</span>
                <span className="max-w-[62%] truncate text-right font-medium text-ink-700">{product?.title ?? "未选择"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">渠道 / 语气</span>
                <span className="text-ink-700">{channel} · {tone}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">营销预算</span>
                <span className="font-medium text-ink-700">{fmtMoney(budget)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">生成条数</span>
                <span className="font-medium text-ink-700">{copies} 条</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">流水线</span>
                <span className="font-medium text-ink-700">{pipeline.length} 步</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-400">关键步骤</span>
                <span className="font-medium text-ink-700">{pipeline.filter((step) => step.critical ?? true).length} 步</span>
              </div>
              <div className="rounded-lg bg-paper-100 px-3 py-2">
                <p className="mb-1.5 text-[10px] text-ink-400">权重最高的 3 项</p>
                <div className="space-y-1">
                  {Object.entries(weights)
                    .sort(([, a], [, b]) => b - a)
                    .slice(0, 3)
                    .map(([key, value]) => (
                      <div key={key} className="flex items-center justify-between">
                        <span className="text-ink-500">{({ goal_completion: "目标达成", marketing_quality: "营销质量", personalization: "个性化", diversity: "多样性", compliance: "合规", efficiency: "效率", stability: "稳定性", cost_control: "成本控制" } as Record<string, string>)[key]}</span>
                        <span className="font-mono text-ink-700">{(value * 100).toFixed(1)}%</span>
                      </div>
                    ))}
                </div>
              </div>

              {submitError ? <p className="rounded-lg bg-red-50 px-2.5 py-2 text-[11px] leading-relaxed text-red-600">{submitError}</p> : null}

              <button type="button" className="btn-accent w-full" onClick={startRun} disabled={starting || pipeline.length === 0}>
                {starting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                {starting ? "正在创建任务…" : "启动任务并查看过程"}
              </button>
              <p className="text-center text-[9px] leading-relaxed text-ink-300">
                默认 Mock 模式无需 API Key。不会产生真实支付、下单或营销触达。
              </p>
            </div>
          </div>

          <div className="card p-4">
            <p className="eyebrow">演示提示</p>
            <ul className="mt-2 space-y-2 text-[11px] leading-relaxed text-ink-500">
              <li className="flex gap-2"><span className="text-clay-500">→</span> 选择「新品上市营销」，直接启动即可看到 7 个步骤的完整演示。</li>
              <li className="flex gap-2"><span className="text-clay-500">→</span> 把某个步骤设为非关键，可在失败时观察降级与稳定性扣分。</li>
              <li className="flex gap-2"><span className="text-clay-500">→</span> 自定义智能体可在「智能体管理」中创建后加入流水线。</li>
            </ul>
          </div>
        </aside>
      </div>

      {/* User / product picker */}
      <Modal
        open={selectOpen !== null}
        onClose={() => setSelectOpen(null)}
        title={selectOpen === "user" ? "选择种子用户" : "选择种子商品"}
        subtitle={selectOpen === "user" ? "画像中的手机号与邮箱均已脱敏。" : "价格、库存与评论摘要来自演示种子数据。"}
        width="max-w-3xl"
        footer={<button type="button" className="btn-ghost" onClick={() => setSelectOpen(null)}>关闭</button>}
      >
        <div className="relative mb-3">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-300" />
          <input className="input pl-9" placeholder={selectOpen === "user" ? "搜索姓名、城市、标签…" : "搜索标题、品牌、卖点…"} value={search} onChange={(event) => setSearch(event.target.value)} autoFocus />
        </div>
        <div className="grid max-h-[52vh] gap-2 overflow-y-auto pr-1 sm:grid-cols-2">
          {selectOpen === "user"
            ? filteredUsers.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`rounded-xl border p-3 text-left transition ${item.id === userId ? "border-clay-500 bg-clay-50/60" : "border-ink-900/[0.07] bg-white/60 hover:border-clay-300"}`}
                  onClick={() => {
                    setUserId(item.id);
                    setSelectOpen(null);
                  }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-[13px] font-medium text-ink-800">{item.name_masked}</p>
                    <span className="tag">{item.lifecycle_stage}</span>
                  </div>
                  <p className="mt-0.5 text-[10px] text-ink-400">{item.id} · {item.city_tier} · {item.age}岁 · {item.price_band}价格带</p>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {item.tags.slice(0, 3).map((tag) => <span key={tag} className="tag">{tag}</span>)}
                  </div>
                </button>
              ))
            : filteredProducts.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`rounded-xl border p-3 text-left transition ${item.id === productId ? "border-clay-500 bg-clay-50/60" : "border-ink-900/[0.07] bg-white/60 hover:border-clay-300"}`}
                  onClick={() => {
                    setProductId(item.id);
                    setSelectOpen(null);
                  }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-[13px] font-medium text-ink-800">{item.title}</p>
                    <span className="font-display text-sm text-clay-600">{fmtMoney(item.price)}</span>
                  </div>
                  <p className="mt-0.5 text-[10px] text-ink-400">{item.brand} · {item.category} · {item.id}</p>
                  <p className="mt-1 line-clamp-1 text-[10px] text-ink-400">{item.selling_points.join(" · ")}</p>
                </button>
              ))}
        </div>
      </Modal>

      {/* Agent picker */}
      <Modal
        open={agentPickerOpen}
        onClose={() => setAgentPickerOpen(false)}
        title="添加智能体到流水线"
        subtitle="只显示已启用且尚未加入流水线的智能体。"
        width="max-w-2xl"
        footer={<button type="button" className="btn-ghost" onClick={() => setAgentPickerOpen(false)}>完成</button>}
      >
        <div className="relative mb-3">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-300" />
          <input className="input pl-9" placeholder="搜索智能体名称、分类…" value={agentSearch} onChange={(event) => setAgentSearch(event.target.value)} autoFocus />
        </div>
        <div className="max-h-[52vh] space-y-2 overflow-y-auto pr-1">
          {addableAgents.length === 0 ? (
            <EmptyState title="没有可添加的智能体" description="可前往智能体管理创建自定义智能体，或先启用已停用的智能体。" />
          ) : (
            addableAgents.map((agent) => (
              <button
                key={agent.id}
                type="button"
                className="flex w-full items-center gap-3 rounded-xl border border-ink-900/[0.07] bg-white/60 p-3 text-left transition hover:border-clay-300"
                onClick={() => {
                  setPipeline((prev) => [
                    ...prev,
                    { agent_key: agent.key, label: agent.name, critical: true, timeout_seconds: agent.timeout_seconds, max_retries: agent.max_retries },
                  ]);
                  setAgentPickerOpen(false);
                  setAgentSearch("");
                  toast(`已添加「${agent.name}」`);
                }}
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-ink-900/[0.05]">
                  <Bot className="h-4 w-4 text-ink-500" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5">
                    <p className="text-[12px] font-medium text-ink-800">{agent.name}</p>
                    <span className="tag">{agent.category}</span>
                    {agent.is_builtin ? <span className="text-[9px] text-ink-300">预置</span> : <span className="text-[9px] text-clay-500">自定义</span>}
                  </div>
                  <p className="mt-0.5 line-clamp-1 text-[10px] text-ink-400">{agent.description}</p>
                </div>
                <Plus className="h-4 w-4 text-ink-300" />
              </button>
            ))
          )}
        </div>
      </Modal>

      {/* JSON import */}
      <Modal
        open={importKind !== null}
        onClose={() => setImportKind(null)}
        title={importKind === "user" ? "粘贴用户 JSON" : "粘贴商品 JSON"}
        subtitle="支持单个对象或数组。服务端会做 Schema 校验、脱敏与去重；单对象创建后自动选中。"
        width="max-w-3xl"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setImportKind(null)}>取消</button>
            <button type="button" className="btn-ghost" onClick={() => runImport(true)} disabled={importBusy}>仅校验</button>
            <button type="button" className="btn-primary" onClick={() => runImport(false)} disabled={importBusy}>
              {importBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileJson className="h-4 w-4" />}
              {importBusy ? "处理中…" : "校验并创建"}
            </button>
          </>
        }
      >
        <textarea className="input min-h-[300px] font-mono text-[12px]" value={importText} onChange={(event) => setImportText(event.target.value)} spellCheck={false} />
        {importResult ? (
          <pre className="mt-3 max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-ink-900/[0.04] px-3 py-2 text-[11px] leading-relaxed text-ink-600">{importResult}</pre>
        ) : null}
      </Modal>

      {/* Custom goal */}
      <Modal
        open={customGoalOpen}
        onClose={() => setCustomGoalOpen(false)}
        title="保存为自定义工作目的"
        subtitle="将当前流水线与权重保存为可复用的目的模板，后续可在工作台直接选择。"
        width="max-w-lg"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setCustomGoalOpen(false)}>取消</button>
            <button type="button" className="btn-primary" onClick={saveCustomGoal} disabled={customGoalBusy}>
              {customGoalBusy ? "保存中…" : "保存目的"}
            </button>
          </>
        }
      >
        <div className="space-y-3">
          <div>
            <label className="label" htmlFor="goal-name">名称</label>
            <input id="goal-name" className="input" value={customGoalName} onChange={(event) => setCustomGoalName(event.target.value)} placeholder="例如：会员日专属组合" maxLength={64} />
          </div>
          <div>
            <label className="label" htmlFor="goal-desc">说明</label>
            <textarea id="goal-desc" className="input min-h-[90px]" value={customGoalDesc} onChange={(event) => setCustomGoalDesc(event.target.value)} placeholder="这个目标适用于什么场景？" />
          </div>
          <div className="rounded-lg bg-ink-900/[0.03] px-3 py-2 text-[11px] text-ink-500">
            将保存 {pipeline.length} 个步骤：{pipeline.map((step) => step.label || agentByKey.get(step.agent_key)?.name || step.agent_key).join(" → ")}
          </div>
        </div>
      </Modal>
    </div>
  );
}
