import { useEffect, useMemo, useState } from "react";
import {
  Bot,
  ChevronDown,
  Copy,
  History,
  Loader2,
  Pencil,
  Play,
  Plus,
  Power,
  RefreshCw,
  Search,
  ShieldAlert,
  Trash2,
  Wrench,
} from "lucide-react";
import type { AgentDefinition, AgentTestResponse, AgentVersion } from "../types";
import { api, errorMessage } from "../api/client";
import { fmtDate, fmtDuration, fmtMoney, prettyJson } from "../lib/utils";
import { PageHeader } from "../components/PageHeader";
import { ConfirmDialog, EmptyState, ErrorBanner, Modal, Spinner } from "../components/ui";
import { useToast } from "../components/Toast";

type EditorTab = "basic" | "schema" | "prompt" | "runtime";

interface AgentForm {
  name: string;
  key: string;
  description: string;
  category: string;
  model_mode: "inherit" | "mock" | "deepseek";
  temperature: number;
  timeout_seconds: number;
  max_retries: number;
  tools: string;
  owner_note: string;
  enabled: boolean;
  simulate_failure: "none" | "error" | "timeout" | "invalid_schema";
  input_schema_text: string;
  output_schema_text: string;
  system_prompt: string;
  prompt_template: string;
  version_note: string;
}

const DEFAULT_OUTPUT_SCHEMA = {
  type: "object",
  required: ["summary", "key_points", "recommendation", "confidence"],
  properties: {
    summary: { type: "string" },
    key_points: { type: "array", items: { type: "string" } },
    recommendation: { type: "string" },
    confidence: { type: "number", minimum: 0, maximum: 1 },
  },
};

const DEFAULT_INPUT_SCHEMA = {
  type: "object",
  properties: { user: { type: "object" }, product: { type: "object" }, params: { type: "object" } },
  required: ["user", "product"],
};

const DEFAULT_TEMPLATE = "请根据以下输入完成任务：\n用户：{{ json:user }}\n商品：{{ json:product }}\n参数：{{ json:params }}\n只输出 JSON。";

const FAILURE_OPTIONS: Array<{ value: AgentForm["simulate_failure"]; label: string; hint: string }> = [
  { value: "none", label: "正常执行", hint: "不注入故障" },
  { value: "error", label: "模拟运行时错误", hint: "立即失败，用于验证关键步骤失败与降级" },
  { value: "timeout", label: "模拟超时", hint: "休眠超过超时阈值，建议把超时设为 2 秒" },
  { value: "invalid_schema", label: "模拟 Schema 校验失败", hint: "输出缺少必填字段，验证结构化校验" },
];

function emptyForm(): AgentForm {
  return {
    name: "",
    key: "",
    description: "",
    category: "自定义",
    model_mode: "inherit",
    temperature: 0.4,
    timeout_seconds: 20,
    max_retries: 1,
    tools: "",
    owner_note: "",
    enabled: true,
    simulate_failure: "none",
    input_schema_text: prettyJson(DEFAULT_INPUT_SCHEMA),
    output_schema_text: prettyJson(DEFAULT_OUTPUT_SCHEMA),
    system_prompt: "你是一名严谨的电商营销智能体。只基于给定输入推断，不编造事实，只输出 JSON。",
    prompt_template: DEFAULT_TEMPLATE,
    version_note: "",
  };
}

function formFromAgent(agent: AgentDefinition): AgentForm {
  return {
    name: agent.name,
    key: agent.key,
    description: agent.description,
    category: agent.category,
    model_mode: agent.model_mode,
    temperature: agent.temperature,
    timeout_seconds: agent.timeout_seconds,
    max_retries: agent.max_retries,
    tools: (agent.tools || []).join(", "),
    owner_note: agent.owner_note,
    enabled: agent.enabled,
    simulate_failure: agent.simulate_failure,
    input_schema_text: prettyJson(agent.input_schema),
    output_schema_text: prettyJson(agent.output_schema),
    system_prompt: agent.system_prompt,
    prompt_template: agent.prompt_template,
    version_note: "",
  };
}

export function AgentsPage() {
  const toast = useToast();
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("全部");
  const [enabledFilter, setEnabledFilter] = useState<"all" | "on" | "off">("all");

  const [editorOpen, setEditorOpen] = useState(false);
  const [editing, setEditing] = useState<AgentDefinition | null>(null);
  const [form, setForm] = useState<AgentForm>(emptyForm());
  const [formTab, setFormTab] = useState<EditorTab>("basic");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [testAgent, setTestAgent] = useState<AgentDefinition | null>(null);
  const [testInput, setTestInput] = useState(prettyJson({ channel: "小红书", tone: "真诚种草" }));
  const [testMode, setTestMode] = useState("inherit");
  const [testBusy, setTestBusy] = useState(false);
  const [testResult, setTestResult] = useState<AgentTestResponse | null>(null);
  const [testError, setTestError] = useState("");
  const [testTab, setTestTab] = useState<"output" | "logs">("output");

  const [versionsAgent, setVersionsAgent] = useState<AgentDefinition | null>(null);
  const [versions, setVersions] = useState<AgentVersion[]>([]);
  const [versionsLoading, setVersionsLoading] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<AgentDefinition | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);

  const load = async () => {
    try {
      const data = await api.agents();
      setAgents(data);
      setError("");
    } catch (exception) {
      setError(errorMessage(exception));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const categories = useMemo(() => ["全部", ...Array.from(new Set(agents.map((agent) => agent.category)))], [agents]);

  const filtered = useMemo(() => {
    const key = q.trim().toLowerCase();
    return agents.filter((agent) => {
      if (category !== "全部" && agent.category !== category) return false;
      if (enabledFilter === "on" && !agent.enabled) return false;
      if (enabledFilter === "off" && agent.enabled) return false;
      if (!key) return true;
      return [agent.name, agent.key, agent.description, agent.category, ...(agent.tools || [])].join(" ").toLowerCase().includes(key);
    });
  }, [agents, q, category, enabledFilter]);

  const stats = useMemo(
    () => ({
      total: agents.length,
      builtin: agents.filter((agent) => agent.is_builtin).length,
      custom: agents.filter((agent) => !agent.is_builtin).length,
      enabled: agents.filter((agent) => agent.enabled).length,
      failure: agents.filter((agent) => agent.simulate_failure !== "none").length,
    }),
    [agents],
  );

  const openCreate = () => {
    setEditing(null);
    setForm(emptyForm());
    setFormTab("basic");
    setFormError("");
    setEditorOpen(true);
  };

  const openEdit = (agent: AgentDefinition) => {
    if (agent.is_builtin) {
      toast("预置智能体不可直接编辑，请先复制为自定义智能体", "info");
      return;
    }
    setEditing(agent);
    setForm(formFromAgent(agent));
    setFormTab("basic");
    setFormError("");
    setEditorOpen(true);
  };

  const save = async () => {
    setFormError("");
    if (!form.name.trim()) {
      setFormError("名称不能为空");
      setFormTab("basic");
      return;
    }
    let inputSchema: Record<string, unknown>;
    let outputSchema: Record<string, unknown>;
    try {
      inputSchema = JSON.parse(form.input_schema_text);
      if (!inputSchema || typeof inputSchema !== "object" || Array.isArray(inputSchema)) throw new Error("输入 Schema 必须是 JSON 对象");
    } catch (exception) {
      setFormError(`输入 Schema 解析失败：${errorMessage(exception)}`);
      setFormTab("schema");
      return;
    }
    try {
      outputSchema = JSON.parse(form.output_schema_text);
      if (!outputSchema || typeof outputSchema !== "object" || Array.isArray(outputSchema)) throw new Error("输出 Schema 必须是 JSON 对象");
    } catch (exception) {
      setFormError(`输出 Schema 解析失败：${errorMessage(exception)}`);
      setFormTab("schema");
      return;
    }
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        name: form.name.trim(),
        description: form.description,
        category: form.category || "自定义",
        input_schema: inputSchema,
        output_schema: outputSchema,
        system_prompt: form.system_prompt,
        prompt_template: form.prompt_template,
        model_mode: form.model_mode,
        temperature: Number(form.temperature),
        timeout_seconds: Number(form.timeout_seconds),
        max_retries: Number(form.max_retries),
        tools: form.tools.split(",").map((tool) => tool.trim()).filter(Boolean),
        owner_note: form.owner_note,
        enabled: form.enabled,
        simulate_failure: form.simulate_failure,
      };
      if (editing) {
        payload.version_note = form.version_note || `更新 v${editing.version + 1}`;
        const updated = await api.updateAgent(editing.id, payload);
        toast(`已保存「${updated.name}」v${updated.version}`);
      } else {
        payload.key = form.key || undefined;
        const created = await api.createAgent(payload);
        toast(`已创建「${created.name}」`);
      }
      setEditorOpen(false);
      await load();
    } catch (exception) {
      setFormError(errorMessage(exception));
    } finally {
      setSaving(false);
    }
  };

  const toggleAgent = async (agent: AgentDefinition) => {
    setAgents((prev) => prev.map((item) => (item.id === agent.id ? { ...item, enabled: !item.enabled } : item)));
    try {
      const updated = await api.patchAgent(agent.id, { enabled: !agent.enabled });
      setAgents((prev) => prev.map((item) => (item.id === agent.id ? updated : item)));
      toast(`${updated.name} 已${updated.enabled ? "启用" : "停用"}`);
    } catch (exception) {
      setAgents((prev) => prev.map((item) => (item.id === agent.id ? agent : item)));
      toast(errorMessage(exception), "error");
    }
  };

  const cloneAgent = async (agent: AgentDefinition) => {
    try {
      const created = await api.cloneAgent(agent.id);
      toast(`已复制为「${created.name}」`);
      await load();
    } catch (exception) {
      toast(errorMessage(exception), "error");
    }
  };

  const openTest = (agent: AgentDefinition) => {
    setTestAgent(agent);
    setTestResult(null);
    setTestError("");
    setTestTab("output");
    setTestInput(prettyJson({ channel: "小红书", tone: "真诚种草" }));
    setTestMode("inherit");
  };

  const runTest = async () => {
    if (!testAgent) return;
    setTestError("");
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(testInput || "{}");
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("测试输入必须是 JSON 对象");
    } catch (exception) {
      setTestError(`测试输入解析失败：${errorMessage(exception)}`);
      return;
    }
    setTestBusy(true);
    setTestResult(null);
    try {
      const result = await api.testAgent(testAgent.id, parsed, testMode);
      setTestResult(result);
    } catch (exception) {
      setTestError(errorMessage(exception));
    } finally {
      setTestBusy(false);
    }
  };

  const openVersions = async (agent: AgentDefinition) => {
    setVersionsAgent(agent);
    setVersions([]);
    setVersionsLoading(true);
    try {
      const data = await api.agentVersions(agent.id);
      setVersions(data);
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setVersionsLoading(false);
    }
  };

  const remove = async () => {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    try {
      await api.deleteAgent(deleteTarget.id);
      toast("智能体已删除");
      setDeleteTarget(null);
      await load();
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setDeleteBusy(false);
    }
  };

  const updateForm = <K extends keyof AgentForm>(key: K, value: AgentForm[K]) => setForm((prev) => ({ ...prev, [key]: value }));

  if (loading) {
    return (
      <div className="card p-6">
        <Spinner label="正在加载智能体…" />
      </div>
    );
  }

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Agents / 智能体管理"
        title="把方法论，封装成可复用的智能体"
        description="创建、版本化、测试与编排自定义智能体。输入输出均经过 JSON Schema 校验；失败与降级会如实记录。"
        actions={
          <>
            <button type="button" className="btn-ghost" onClick={() => void load()}>
              <RefreshCw className="h-4 w-4" />
              刷新
            </button>
            <button type="button" className="btn-primary" onClick={openCreate}>
              <Plus className="h-4 w-4" />
              新建智能体
            </button>
          </>
        }
      />

      {error ? <ErrorBanner message={error} onRetry={() => void load()} /> : null}

      <div className="mb-5 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        {[
          { label: "全部智能体", value: stats.total, hint: `预置 ${stats.builtin} · 自定义 ${stats.custom}` },
          { label: "已启用", value: stats.enabled, hint: "可加入流水线" },
          { label: "自定义", value: stats.custom, hint: "可编辑与删除" },
          { label: "故障注入中", value: stats.failure, hint: "用于验证失败路径" },
        ].map((item) => (
          <div key={item.label} className="card px-4 py-3.5">
            <p className="text-[10px] uppercase tracking-[0.12em] text-ink-400">{item.label}</p>
            <p className="stat-value mt-1">{item.value}</p>
            <p className="mt-0.5 text-[10px] text-ink-400">{item.hint}</p>
          </div>
        ))}
      </div>

      <div className="card mb-4 flex flex-col gap-3 p-3.5 lg:flex-row lg:items-center lg:justify-between">
        <div className="relative flex-1 lg:max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-300" />
          <input className="input pl-9" placeholder="搜索名称、Key、描述、工具…" value={q} onChange={(event) => setQ(event.target.value)} />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {categories.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setCategory(item)}
              className={`rounded-full border px-2.5 py-1 text-[11px] transition ${category === item ? "border-ink-900 bg-ink-900 text-paper-50" : "border-ink-900/10 bg-white/60 text-ink-500 hover:border-clay-300"}`}
            >
              {item}
            </button>
          ))}
          <span className="mx-1 h-4 w-px bg-ink-900/10" />
          {(
            [
              { key: "all", label: "全部" },
              { key: "on", label: "启用" },
              { key: "off", label: "停用" },
            ] as const
          ).map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setEnabledFilter(item.key)}
              className={`rounded-full px-2.5 py-1 text-[11px] transition ${enabledFilter === item.key ? "bg-clay-500 text-white" : "bg-ink-900/[0.04] text-ink-500 hover:bg-ink-900/[0.08]"}`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="没有匹配的智能体" description="调整搜索或筛选条件，或创建一个新的自定义智能体。" action={<button type="button" className="btn-primary" onClick={openCreate}>新建智能体</button>} />
      ) : (
        <div className="space-y-2.5">
          {filtered.map((agent) => (
            <article key={agent.id} className={`card p-4 transition ${agent.enabled ? "" : "opacity-70"}`}>
              <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
                <div className="flex min-w-0 flex-1 items-start gap-3">
                  <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${agent.is_builtin ? "bg-ink-900 text-paper-50" : "bg-clay-50 text-clay-600"}`}>
                    <Bot className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <h3 className="text-[14px] font-semibold text-ink-900">{agent.name}</h3>
                      <span className="tag">{agent.category}</span>
                      <span className="rounded bg-ink-900/[0.05] px-1.5 py-0.5 font-mono text-[9px] text-ink-400">v{agent.version}</span>
                      {agent.is_builtin ? <span className="rounded bg-sky-50 px-1.5 py-0.5 text-[9px] text-sky-700">预置</span> : <span className="rounded bg-clay-50 px-1.5 py-0.5 text-[9px] text-clay-700">自定义</span>}
                      {agent.simulate_failure !== "none" ? (
                        <span className="inline-flex items-center gap-1 rounded bg-amber-50 px-1.5 py-0.5 text-[9px] text-amber-700">
                          <ShieldAlert className="h-2.5 w-2.5" />
                          故障注入：{agent.simulate_failure}
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-ink-400">{agent.description}</p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-ink-400">
                      <span className="font-mono">{agent.key}</span>
                      <span>温度 {agent.temperature}</span>
                      <span>超时 {agent.timeout_seconds}s</span>
                      <span>重试 {agent.max_retries}</span>
                      <span className="inline-flex items-center gap-1"><Wrench className="h-2.5 w-2.5" />{agent.tools.length} 个工具</span>
                      <span>{agent.model_mode === "inherit" ? "跟随全局模型" : agent.model_mode}</span>
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-1.5 lg:justify-end">
                  <button
                    type="button"
                    role="switch"
                    aria-checked={agent.enabled}
                    onClick={() => toggleAgent(agent)}
                    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] transition ${agent.enabled ? "border-moss-500/20 bg-moss-500/[0.07] text-moss-600" : "border-ink-900/10 bg-ink-900/[0.03] text-ink-400"}`}
                  >
                    <Power className="h-3 w-3" />
                    {agent.enabled ? "已启用" : "已停用"}
                  </button>
                  <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => openTest(agent)}>
                    <Play className="h-3.5 w-3.5" />
                    测试
                  </button>
                  <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => openEdit(agent)} disabled={agent.is_builtin} title={agent.is_builtin ? "预置智能体请复制后编辑" : "编辑"}>
                    <Pencil className="h-3.5 w-3.5" />
                    编辑
                  </button>
                  <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => void openVersions(agent)}>
                    <History className="h-3.5 w-3.5" />
                    版本
                  </button>
                  <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px]" onClick={() => cloneAgent(agent)}>
                    <Copy className="h-3.5 w-3.5" />
                    复制
                  </button>
                  <button type="button" className="btn-ghost !px-2.5 !py-1.5 text-[11px] !text-red-600" onClick={() => setDeleteTarget(agent)} disabled={agent.is_builtin}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Editor */}
      <Modal
        open={editorOpen}
        onClose={() => setEditorOpen(false)}
        title={editing ? `编辑智能体 · ${editing.name}` : "新建自定义智能体"}
        subtitle={editing ? "保存后会生成新版本快照，历史版本仍可查看。" : "创建后可在工作台加入任意流水线，或单独测试运行。"}
        width="max-w-4xl"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setEditorOpen(false)} disabled={saving}>取消</button>
            <button type="button" className="btn-accent" onClick={save} disabled={saving}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              {saving ? "保存中…" : editing ? "保存并生成新版本" : "创建智能体"}
            </button>
          </>
        }
      >
        <div className="mb-4 flex flex-wrap gap-1 border-b border-ink-900/[0.07]">
          {(
            [
              { key: "basic", label: "基本信息" },
              { key: "schema", label: "JSON Schema" },
              { key: "prompt", label: "提示词" },
              { key: "runtime", label: "运行参数" },
            ] as const
          ).map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setFormTab(item.key)}
              className={`border-b-2 px-3 py-2 text-[12px] transition ${formTab === item.key ? "border-clay-500 font-medium text-clay-700" : "border-transparent text-ink-400 hover:text-ink-700"}`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {formError ? <div className="mb-3 rounded-lg bg-red-50 px-3 py-2 text-[11px] leading-relaxed text-red-600">{formError}</div> : null}

        {formTab === "basic" ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="agent-name">名称 *</label>
              <input id="agent-name" className="input" value={form.name} onChange={(event) => updateForm("name", event.target.value)} maxLength={64} />
            </div>
            <div>
              <label className="label" htmlFor="agent-key">Key {editing ? "（创建后不可修改）" : "（可选）"}</label>
              <input id="agent-key" className="input font-mono" value={form.key} onChange={(event) => updateForm("key", event.target.value)} disabled={Boolean(editing)} placeholder="自动生成" />
            </div>
            <div>
              <label className="label" htmlFor="agent-category">分类</label>
              <input id="agent-category" className="input" value={form.category} onChange={(event) => updateForm("category", event.target.value)} />
            </div>
            <div>
              <label className="label" htmlFor="agent-tools">可用工具（逗号分隔）</label>
              <input id="agent-tools" className="input" value={form.tools} onChange={(event) => updateForm("tools", event.target.value)} placeholder="channel_specs, compliance_lexicon" />
            </div>
            <div className="sm:col-span-2">
              <label className="label" htmlFor="agent-desc">描述</label>
              <textarea id="agent-desc" className="input min-h-[72px]" value={form.description} onChange={(event) => updateForm("description", event.target.value)} />
            </div>
            <div className="sm:col-span-2">
              <label className="label" htmlFor="agent-note">负责人备注</label>
              <textarea id="agent-note" className="input min-h-[60px]" value={form.owner_note} onChange={(event) => updateForm("owner_note", event.target.value)} />
            </div>
            <label className="flex items-center gap-2 text-[12px] text-ink-600">
              <input type="checkbox" checked={form.enabled} onChange={(event) => updateForm("enabled", event.target.checked)} className="h-3.5 w-3.5 rounded accent-clay-500" />
              创建后立即启用
            </label>
            {editing ? (
              <div>
                <label className="label" htmlFor="version-note">版本说明</label>
                <input id="version-note" className="input" value={form.version_note} onChange={(event) => updateForm("version_note", event.target.value)} placeholder={`更新 v${editing.version + 1}`} />
              </div>
            ) : null}
          </div>
        ) : null}

        {formTab === "schema" ? (
          <div className="grid gap-4 lg:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="label !mb-0" htmlFor="input-schema">输入 JSON Schema</label>
                <span className="text-[10px] text-ink-300">默认要求 user / product</span>
              </div>
              <textarea id="input-schema" className="input min-h-[300px] font-mono text-[11px]" value={form.input_schema_text} onChange={(event) => updateForm("input_schema_text", event.target.value)} spellCheck={false} />
            </div>
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="label !mb-0" htmlFor="output-schema">输出 JSON Schema</label>
                <span className="text-[10px] text-ink-300">解析失败会回退到 Mock</span>
              </div>
              <textarea id="output-schema" className="input min-h-[300px] font-mono text-[11px]" value={form.output_schema_text} onChange={(event) => updateForm("output_schema_text", event.target.value)} spellCheck={false} />
            </div>
            <p className="text-[10px] leading-relaxed text-ink-400 lg:col-span-2">
              使用 Draft 2020-12 JSON Schema。服务端会校验 Schema 本身是否合法，并在每次运行时校验智能体的输入与输出；不满足必填字段或类型时，该步骤视为失败并触发重试/降级。
            </p>
          </div>
        ) : null}

        {formTab === "prompt" ? (
          <div className="space-y-3">
            <div>
              <label className="label" htmlFor="system-prompt">系统提示词</label>
              <textarea id="system-prompt" className="input min-h-[120px]" value={form.system_prompt} onChange={(event) => updateForm("system_prompt", event.target.value)} />
            </div>
            <div>
              <label className="label" htmlFor="prompt-template">用户提示词模板</label>
              <textarea id="prompt-template" className="input min-h-[220px] font-mono text-[12px]" value={form.prompt_template} onChange={(event) => updateForm("prompt_template", event.target.value)} />
            </div>
            <div className="rounded-lg bg-ink-900/[0.03] px-3 py-2.5 text-[10px] leading-relaxed text-ink-500">
              支持占位符：<code className="font-mono">{"{{ input }}"}</code>
              <code className="ml-2 font-mono">{"{{ json:user }}"}</code>
              <code className="ml-2 font-mono">{"{{ channel }}"}</code>
              <code className="ml-2 font-mono">{"{{ steps.marketing_copy.copies[0].title }}"}</code>
              。前序步骤产物可通过 <code className="font-mono">steps.&lt;step_key&gt;.*</code> 引用；路径不存在时替换为「（未提供）」。
            </div>
          </div>
        ) : null}

        {formTab === "runtime" ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="model-mode">模型模式</label>
              <select id="model-mode" className="input" value={form.model_mode} onChange={(event) => updateForm("model_mode", event.target.value as AgentForm["model_mode"])}>
                <option value="inherit">跟随全局设置</option>
                <option value="mock">强制 Mock</option>
                <option value="deepseek">强制 DeepSeek（未配置 Key 会降级）</option>
              </select>
            </div>
            <div>
              <label className="label" htmlFor="temperature">温度（0–2）</label>
              <input id="temperature" type="number" min={0} max={2} step={0.1} className="input" value={form.temperature} onChange={(event) => updateForm("temperature", Number(event.target.value))} />
            </div>
            <div>
              <label className="label" htmlFor="timeout">超时（秒）</label>
              <input id="timeout" type="number" min={1} max={120} className="input" value={form.timeout_seconds} onChange={(event) => updateForm("timeout_seconds", Number(event.target.value))} />
            </div>
            <div>
              <label className="label" htmlFor="retries">最大重试次数</label>
              <input id="retries" type="number" min={0} max={5} className="input" value={form.max_retries} onChange={(event) => updateForm("max_retries", Number(event.target.value))} />
            </div>
            <div className="sm:col-span-2">
              <label className="label" htmlFor="failure">故障注入（仅模拟环境）</label>
              <select id="failure" className="input" value={form.simulate_failure} onChange={(event) => updateForm("simulate_failure", event.target.value as AgentForm["simulate_failure"])}>
                {FAILURE_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
              <p className="mt-1 text-[10px] text-ink-400">{FAILURE_OPTIONS.find((item) => item.value === form.simulate_failure)?.hint}</p>
            </div>
            <div className="rounded-lg bg-amber-50/70 px-3 py-2.5 text-[10px] leading-relaxed text-amber-800 sm:col-span-2">
              故障注入是刻意提供的测试能力：用于验证关键步骤失败、非关键步骤降级、超时与稳定性评分。生产环境不应开启。
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Tester */}
      <Modal
        open={testAgent !== null}
        onClose={() => setTestAgent(null)}
        title={`测试运行 · ${testAgent?.name ?? ""}`}
        subtitle="测试运行不写入任务历史。未提供的 user/product 会自动填充种子数据。"
        width="max-w-4xl"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setTestAgent(null)}>关闭</button>
            <button type="button" className="btn-accent" onClick={runTest} disabled={testBusy}>
              {testBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              {testBusy ? "运行中…" : "运行测试"}
            </button>
          </>
        }
      >
        <div className="grid gap-4 lg:grid-cols-2">
          <div>
            <label className="label" htmlFor="test-input">输入 JSON</label>
            <textarea id="test-input" className="input min-h-[260px] font-mono text-[11px]" value={testInput} onChange={(event) => setTestInput(event.target.value)} spellCheck={false} />
            <div className="mt-2 flex items-center gap-2">
              <label className="text-[10px] text-ink-400" htmlFor="test-mode">模型覆盖</label>
              <select id="test-mode" className="input !w-auto !py-1.5 text-[11px]" value={testMode} onChange={(event) => setTestMode(event.target.value)}>
                <option value="inherit">跟随全局</option>
                <option value="mock">Mock</option>
                <option value="deepseek">DeepSeek</option>
              </select>
              <button
                type="button"
                className="text-[10px] text-clay-600 hover:underline"
                onClick={() => setTestInput(prettyJson({ channel: "小红书", tone: "真诚种草", copies_count: 3 }))}
              >
                重置样例
              </button>
            </div>
          </div>
          <div>
            <div className="mb-2 flex items-center justify-between">
              <span className="label !mb-0">运行结果</span>
              {testResult ? (
                <div className="flex flex-wrap gap-1">
                  <span className={`rounded px-1.5 py-0.5 text-[9px] ${testResult.ok ? "bg-moss-500/10 text-moss-600" : "bg-red-50 text-red-600"}`}>{testResult.ok ? "成功" : "失败"}</span>
                  <span className="tag">{testResult.provider}</span>
                  <span className="tag">{fmtDuration(testResult.latency_ms)}</span>
                  <span className="tag">{testResult.tokens} tokens</span>
                  <span className="tag">{fmtMoney(testResult.cost)}</span>
                </div>
              ) : null}
            </div>
            {testError ? <div className="rounded-lg bg-red-50 px-3 py-2 text-[11px] text-red-600">{testError}</div> : null}
            {testResult ? (
              <div className="space-y-2">
                {testResult.fallback ? <div className="rounded-lg bg-amber-50 px-2.5 py-2 text-[10px] leading-relaxed text-amber-800">已降级：{testResult.fallback_reason}</div> : null}
                {!testResult.schema_valid ? (
                  <div className="rounded-lg bg-red-50 px-2.5 py-2 text-[10px] leading-relaxed text-red-700">
                    Schema 校验失败：{testResult.schema_errors.join("；")}
                  </div>
                ) : null}
                <div className="flex gap-1">
                  {(["output", "logs"] as const).map((key) => (
                    <button key={key} type="button" className={`rounded px-2 py-1 text-[10px] ${testTab === key ? "bg-ink-900 text-paper-50" : "bg-ink-900/[0.04] text-ink-500"}`} onClick={() => setTestTab(key)}>
                      {key === "output" ? "结构化输出" : `日志 (${testResult.logs.length})`}
                    </button>
                  ))}
                </div>
                {testTab === "output" ? (
                  <pre className="json-block max-h-[300px]">{prettyJson(testResult.output)}</pre>
                ) : (
                  <div className="max-h-[300px] overflow-y-auto rounded-xl bg-ink-900 p-3 font-mono text-[10px] leading-relaxed">
                    {testResult.logs.map((log, index) => (
                      <div key={index} className="flex gap-2 border-b border-white/[0.04] py-1 last:border-0">
                        <span className={log.level === "error" ? "text-red-400" : log.level === "warn" ? "text-amber-300" : "text-emerald-300/80"}>{log.level}</span>
                        <span className="text-paper-300">{log.message}</span>
                      </div>
                    ))}
                  </div>
                )}
                {testResult.error ? <p className="text-[10px] text-red-600">{testResult.error}</p> : null}
              </div>
            ) : (
              <div className="flex h-[260px] items-center justify-center rounded-xl border border-dashed border-ink-900/10 text-[11px] text-ink-300">
                {testBusy ? "正在调用智能体…" : "点击「运行测试」查看结构化输出与日志"}
              </div>
            )}
          </div>
        </div>
      </Modal>

      {/* Versions */}
      <Modal
        open={versionsAgent !== null}
        onClose={() => setVersionsAgent(null)}
        title={`版本记录 · ${versionsAgent?.name ?? ""}`}
        subtitle="每次保存内容变更都会生成版本快照；仅启停不产生新版本。"
        width="max-w-3xl"
        footer={<button type="button" className="btn-ghost" onClick={() => setVersionsAgent(null)}>关闭</button>}
      >
        {versionsLoading ? (
          <Spinner label="加载版本…" />
        ) : versions.length === 0 ? (
          <EmptyState title="暂无版本记录" />
        ) : (
          <div className="space-y-2">
            {versions.map((version) => (
              <details key={version.id} className="rounded-xl border border-ink-900/[0.07] bg-white/60 px-3 py-2.5">
                <summary className="flex cursor-pointer flex-wrap items-center gap-2 text-[12px]">
                  <span className="rounded bg-ink-900 px-1.5 py-0.5 font-mono text-[10px] text-paper-50">v{version.version}</span>
                  <span className="text-ink-600">{version.note}</span>
                  <span className="ml-auto text-[10px] text-ink-400">{fmtDate(version.created_at)}</span>
                  <ChevronDown className="h-3.5 w-3.5 text-ink-400" />
                </summary>
                <pre className="json-block mt-2 max-h-64">{prettyJson(version.snapshot)}</pre>
              </details>
            ))}
          </div>
        )}
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        title="删除自定义智能体？"
        description={`「${deleteTarget?.name ?? ""}」将从智能体列表移除。历史运行中的步骤快照与产物会保留，但之后无法再加入新的流水线。`}
        confirmText="删除"
        danger
        busy={deleteBusy}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => void remove()}
      />
    </div>
  );
}
