import { useEffect, useState } from "react";
import {
  Check,
  CheckCircle2,
  ClipboardPaste,
  Database,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  PlugZap,
  RefreshCw,
  Save,
  Server,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  TriangleAlert,
  XCircle,
} from "lucide-react";
import type { DeepSeekTestResult, Settings } from "../types";
import { api, errorMessage } from "../api/client";
import { useMeta } from "../lib/meta";
import { PageHeader } from "../components/PageHeader";
import { Spinner } from "../components/ui";
import { WeightEditor } from "../components/WeightEditor";
import { useToast } from "../components/Toast";
import { normalizeWeights } from "../lib/utils";

function normalizeBaseUrl(raw: string): string {
  let url = raw.trim().replace(/^["'`]|["'`]$/g, "").replace(/\/+$/, "");
  url = url.replace(/\/chat\/completions$/i, "").replace(/\/v1$/i, "");
  return url.replace(/\/+$/, "");
}

function maskDraft(key: string): string {
  const trimmed = key.trim();
  if (!trimmed) return "";
  return trimmed.length <= 8 ? "****" : `****${trimmed.slice(-4)}`;
}

function parseApiPaste(text: string): { key: string; baseUrl: string; model: string; note: string } {
  const raw = text.trim();
  if (!raw) return { key: "", baseUrl: "", model: "", note: "请先粘贴 API Key、Base URL 或 JSON 配置" };
  let key = "";
  let baseUrl = "";
  let model = "";

  try {
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      key = String(parsed.api_key || parsed.apiKey || parsed.key || parsed.DEEPSEEK_API_KEY || "").trim();
      baseUrl = String(parsed.base_url || parsed.baseUrl || parsed.url || parsed.BASE_URL || parsed.api_base || "").trim();
      model = String(parsed.model || parsed.MODEL || "").trim();
    }
  } catch {
    /* not JSON, parse below */
  }

  if (!key) {
    const bearer = raw.match(/Bearer\s+([A-Za-z0-9._\-]+)/i);
    const keyValue = raw.match(/(?:DEEPSEEK_API_KEY|API_KEY|api_key|apiKey)\s*[:=]\s*["']?([A-Za-z0-9._\-]{6,})/i);
    const sk = raw.match(/sk-[A-Za-z0-9._\-]{8,}/);
    key = (bearer?.[1] || keyValue?.[1] || sk?.[0] || "").trim();
    if (!key && /^sk-[A-Za-z0-9._\-]+$/.test(raw)) key = raw;
  }
  if (!baseUrl) {
    const urlMatch = raw.match(/https?:\/\/[^\s"'<>]+/i);
    baseUrl = urlMatch?.[0] || "";
  }
  if (!model) {
    const modelMatch = raw.match(/(?:DEEPSEEK_MODEL|MODEL|model|模型)\s*[:=]\s*["']?([A-Za-z0-9._\-/]+)/i);
    model = modelMatch?.[1] || "";
  }

  baseUrl = normalizeBaseUrl(baseUrl);
  const parts = [
    key ? `Key ${maskDraft(key)}` : "",
    baseUrl ? `Base URL ${baseUrl}` : "",
    model ? `模型 ${model}` : "",
  ].filter(Boolean);
  return {
    key,
    baseUrl,
    model,
    note: parts.length ? `已识别：${parts.join(" · ")}` : "未识别到可用的 Key / URL / 模型，请检查粘贴内容",
  };
}

export function SettingsPage() {
  const toast = useToast();
  const meta = useMeta();
  const [form, setForm] = useState<Settings | null>(null);
  const [absoluteText, setAbsoluteText] = useState("");
  const [complianceText, setComplianceText] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [pasteText, setPasteText] = useState("");
  const [apiKeyDraft, setApiKeyDraft] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [parseNote, setParseNote] = useState("");
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<DeepSeekTestResult | null>(null);
  const [clearingKey, setClearingKey] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.settings();
      setForm({ ...data, weights: normalizeWeights(data.weights) });
      setAbsoluteText((data.absolute_words || []).join("\n"));
      setComplianceText((data.compliance_words || []).join("\n"));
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

  const update = <K extends keyof Settings>(key: K, value: Settings[K]) => {
    setForm((prev) => (prev ? { ...prev, [key]: value } : prev));
  };

  const save = async () => {
    if (!form) return;
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        model_mode: form.model_mode,
        deepseek_model: form.deepseek_model,
        deepseek_base_url: form.deepseek_base_url,
        temperature: Number(form.temperature),
        mock_latency_ms: Number(form.mock_latency_ms),
        default_budget: Number(form.default_budget),
        default_compute_budget: Number(form.default_compute_budget),
        latency_budget_ms: Number(form.latency_budget_ms),
        weights: form.weights,
        absolute_words: absoluteText.split(/[\n,，]/).map((word) => word.trim()).filter(Boolean),
        compliance_words: complianceText.split(/[\n,，]/).map((word) => word.trim()).filter(Boolean),
      };
      if (apiKeyDraft.trim()) payload.deepseek_api_key = apiKeyDraft.trim();
      const updated = await api.updateSettings(payload);
      setForm({ ...updated, weights: normalizeWeights(updated.weights) });
      setAbsoluteText((updated.absolute_words || []).join("\n"));
      setComplianceText((updated.compliance_words || []).join("\n"));
      setApiKeyDraft("");
      await meta.refresh();
      toast("设置已保存，新的任务将使用最新配置");
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setSaving(false);
    }
  };

  const parsePaste = () => {
    const parsed = parseApiPaste(pasteText);
    setParseNote(parsed.note);
    if (parsed.key) setApiKeyDraft(parsed.key);
    if (parsed.baseUrl) update("deepseek_base_url", parsed.baseUrl);
    if (parsed.model) update("deepseek_model", parsed.model);
    if (!parsed.key && !parsed.baseUrl && !parsed.model) {
      toast("没有识别到 API Key、Base URL 或模型名", "error");
    } else {
      toast("已识别并填入，确认后点击「保存并测试」");
    }
  };

  const testConnection = async (override?: Settings) => {
    const target = override ?? form;
    if (!target) return;
    setTesting(true);
    setTestResult(null);
    try {
      const result = await api.testDeepSeek({
        api_key: apiKeyDraft.trim() || undefined,
        base_url: target.deepseek_base_url,
        model: target.deepseek_model,
      });
      setTestResult(result);
      if (result.ok) toast("DeepSeek 连接成功");
      else toast("DeepSeek 连接失败，请查看下方信息", "error");
    } catch (exception) {
      setTestResult({
        ok: false,
        model: target.deepseek_model,
        latency_ms: 0,
        message: errorMessage(exception),
      });
      toast(errorMessage(exception), "error");
    } finally {
      setTesting(false);
    }
  };

  const saveAndTest = async () => {
    if (!form) return;
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        model_mode: "deepseek",
        deepseek_model: form.deepseek_model,
        deepseek_base_url: form.deepseek_base_url,
      };
      if (apiKeyDraft.trim()) payload.deepseek_api_key = apiKeyDraft.trim();
      const updated = await api.updateSettings(payload);
      setForm({ ...updated, weights: normalizeWeights(updated.weights) });
      setApiKeyDraft("");
      await meta.refresh();
      toast("真实模型配置已保存，正在测试连接…");
      await testConnection(updated);
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setSaving(false);
    }
  };

  const clearSavedKey = async () => {
    if (!form || !form.deepseek_api_key_set) return;
    if (form.deepseek_key_source === "env") {
      toast("当前 Key 来自环境变量，请在系统环境中移除", "info");
      return;
    }
    setClearingKey(true);
    try {
      const updated = await api.updateSettings({ deepseek_api_key: "" });
      setForm({ ...updated, weights: normalizeWeights(updated.weights) });
      setApiKeyDraft("");
      setTestResult(null);
      await meta.refresh();
      toast("已清除本机保存的 API Key");
    } catch (exception) {
      toast(errorMessage(exception), "error");
    } finally {
      setClearingKey(false);
    }
  };

  if (loading) {
    return <div className="card p-6"><Spinner label="正在读取设置…" /></div>;
  }

  if (!form) {
    return <div className="card p-6 text-sm text-red-600">{error || "设置加载失败"}</div>;
  }

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Settings / 设置"
        title="模型、预算与评分口径"
        description="所有配置持久化在 SQLite 中。API Key 可来自环境变量或设置页，本机加密保存，接口只返回掩码，不返回明文。"
        actions={
          <>
            <button type="button" className="btn-ghost" onClick={() => void load()} disabled={saving}>
              <RefreshCw className="h-4 w-4" />
              重新载入
            </button>
            <button type="button" className="btn-primary" onClick={save} disabled={saving}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              {saving ? "保存中…" : "保存设置"}
            </button>
          </>
        }
      />

      <div className="grid gap-4 xl:grid-cols-12">
        <div className="space-y-4 xl:col-span-7">
          <section className="card overflow-hidden">
            <div className="flex items-start justify-between gap-3 border-b border-ink-900/[0.06] bg-ink-900 px-4 py-3.5 text-paper-50">
              <div>
                <p className="text-[10px] uppercase tracking-[0.18em] text-paper-400/60">Quick Connect / 快捷接入</p>
                <h2 className="mt-1 font-display text-lg">粘贴 API 接口，立即接入</h2>
                <p className="mt-1 text-[11px] leading-relaxed text-paper-300/70">
                  支持 API Key、Base URL、模型名、JSON 或多行 env 配置；自动识别后填入下方字段。
                </p>
              </div>
              <ClipboardPaste className="h-5 w-5 text-clay-300" />
            </div>
            <div className="space-y-3 p-4">
              <textarea
                id="api-paste"
                className="input min-h-[86px] font-mono text-[11px]"
                placeholder={'sk-xxxxxxxxxxxxxxxx\nhttps://api.deepseek.com\n或 {"api_key":"sk-...","base_url":"https://api.deepseek.com","model":"deepseek-chat"}'}
                value={pasteText}
                onChange={(event) => {
                  setPasteText(event.target.value);
                  setParseNote("");
                }}
                spellCheck={false}
              />
              <div className="flex flex-wrap items-center gap-2">
                <button type="button" className="btn-ghost !px-3 !py-2 text-[11px]" onClick={parsePaste} disabled={!pasteText.trim()}>
                  <ClipboardPaste className="h-3.5 w-3.5" />
                  识别并填入
                </button>
                <button type="button" className="btn-primary !px-3 !py-2 text-[11px]" onClick={saveAndTest} disabled={saving || testing}>
                  {saving || testing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PlugZap className="h-3.5 w-3.5" />}
                  {saving ? "保存中…" : testing ? "测试中…" : "保存并测试"}
                </button>
                <button type="button" className="btn-ghost !px-3 !py-2 text-[11px]" onClick={() => void testConnection()} disabled={testing || saving}>
                  <PlugZap className="h-3.5 w-3.5" />
                  测试连接
                </button>
                <button
                  type="button"
                  className="ml-auto text-[11px] text-ink-400 hover:text-clay-600"
                  onClick={() => {
                    setPasteText("");
                    setParseNote("");
                    setApiKeyDraft("");
                    setTestResult(null);
                  }}
                >
                  清空输入
                </button>
              </div>
              {parseNote ? <p className="rounded-lg bg-ink-900/[0.03] px-3 py-2 text-[11px] text-ink-500">{parseNote}</p> : null}

              <div className="grid gap-2 sm:grid-cols-[1fr_auto]">
                <div>
                  <label className="label" htmlFor="api-key-input">
                    API Key {form.deepseek_key_source === "env" ? "（环境变量优先）" : ""}
                  </label>
                  <div className="relative">
                    <input
                      id="api-key-input"
                      type={showKey ? "text" : "password"}
                      className="input pr-10 font-mono text-[11px]"
                      value={apiKeyDraft}
                      onChange={(event) => setApiKeyDraft(event.target.value)}
                      placeholder={form.deepseek_api_key_set ? `已保存 ${form.deepseek_api_key_hint}，留空保持不变` : "粘贴或输入 sk-..."}
                      autoComplete="off"
                    />
                    <button
                      type="button"
                      aria-label={showKey ? "隐藏 API Key" : "显示 API Key"}
                      className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-ink-400 hover:bg-ink-900/5"
                      onClick={() => setShowKey((prev) => !prev)}
                    >
                      {showKey ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                    </button>
                  </div>
                </div>
                <div className="flex items-end">
                  <button type="button" className="btn-ghost !px-3 !py-2 text-[11px]" onClick={() => void clearSavedKey()} disabled={!form.deepseek_api_key_set || clearingKey || form.deepseek_key_source === "env"}>
                    {clearingKey ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                    清除已保存 Key
                  </button>
                </div>
              </div>
              <div className={`flex items-start gap-2 rounded-lg px-3 py-2 text-[11px] ${form.deepseek_configured ? "bg-moss-500/[0.07] text-moss-600" : "bg-amber-50 text-amber-800"}`}>
                {form.deepseek_configured ? <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" /> : <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />}
                <span>
                  {form.deepseek_configured
                    ? `已配置：${form.deepseek_api_key_hint}（${form.deepseek_key_source === "env" ? "环境变量，优先于设置页" : "本机加密保存"}）。输入新 Key 并保存会覆盖设置页中的旧 Key。`
                    : "尚未配置 API Key。粘贴后点击「保存并测试」，或设置环境变量 DEEPSEEK_API_KEY 后重启。"}
                </span>
              </div>
              {testResult ? (
                <div className={`rounded-lg border px-3 py-2 text-[11px] ${testResult.ok ? "border-moss-500/20 bg-moss-500/[0.06] text-moss-600" : "border-red-200 bg-red-50 text-red-700"}`}>
                  <div className="flex items-center gap-1.5 font-medium">
                    {testResult.ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                    {testResult.ok ? "连接成功" : "连接失败"}
                    <span className="font-normal opacity-70">· {testResult.model} · {testResult.latency_ms} ms</span>
                  </div>
                  <p className="mt-0.5 leading-relaxed opacity-80">{testResult.message}</p>
                </div>
              ) : null}
              <p className="text-[10px] leading-relaxed text-ink-400">
                Key 仅用于服务端调用模型；Windows 下使用 DPAPI 按当前用户加密存储，其他平台使用带标记的本地编码。GET /api/settings 只返回掩码与来源，不会返回明文；Key 也不会写入运行产物或导出报告。
              </p>
            </div>
          </section>

          <section className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <p className="eyebrow">模型模式</p>
                <h2 className="mt-1 font-display text-lg text-ink-900">Mock 或 DeepSeek</h2>
              </div>
              <KeyRound className="h-4 w-4 text-ink-300" />
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {(
                [
                  { value: "mock" as const, title: "Mock LLM", desc: "确定性规则生成器，无需 Key，离线可运行，适合演示与测试。", icon: Sparkles },
                  { value: "deepseek" as const, title: "DeepSeek", desc: "真实模型调用，统一 JSON 输出；失败会显式降级到 Mock。", icon: Server },
                ]
              ).map((option) => {
                const Icon = option.icon;
                const active = form.model_mode === option.value;
                return (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => update("model_mode", option.value)}
                    className={`rounded-xl border p-3.5 text-left transition ${active ? "border-ink-900 bg-ink-900 text-paper-50" : "border-ink-900/[0.08] bg-white/60 hover:border-clay-300"}`}
                  >
                    <div className="flex items-center justify-between">
                      <Icon className={`h-4 w-4 ${active ? "text-clay-300" : "text-clay-500"}`} />
                      {active ? <Check className="h-4 w-4 text-clay-300" /> : null}
                    </div>
                    <p className={`mt-2 text-[13px] font-semibold ${active ? "text-paper-50" : "text-ink-800"}`}>{option.title}</p>
                    <p className={`mt-1 text-[10px] leading-relaxed ${active ? "text-paper-300/70" : "text-ink-400"}`}>{option.desc}</p>
                  </button>
                );
              })}
            </div>

            <div className={`mt-3 flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] ${form.deepseek_configured ? "bg-moss-500/[0.07] text-moss-600" : "bg-amber-50 text-amber-800"}`}>
              {form.deepseek_configured ? <Check className="h-3.5 w-3.5" /> : <TriangleAlert className="h-3.5 w-3.5" />}
              {form.deepseek_configured
                ? `Key 已就绪（${form.deepseek_api_key_hint}）。选择 DeepSeek 后任务会发起真实调用；失败会显式降级。`
                : "尚未配置 Key。选择 DeepSeek 后任务会明确降级到 Mock，并在步骤日志与稳定性评分中标注。"}
            </div>

            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="ds-model">DeepSeek 模型</label>
                <input id="ds-model" className="input" value={form.deepseek_model} onChange={(event) => update("deepseek_model", event.target.value)} />
              </div>
              <div>
                <label className="label" htmlFor="ds-url">Base URL</label>
                <input id="ds-url" className="input" value={form.deepseek_base_url} onChange={(event) => update("deepseek_base_url", event.target.value)} />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="temperature">全局温度（0–2）</label>
                <div className="flex items-center gap-3">
                  <input id="temperature" type="range" min={0} max={2} step={0.05} value={form.temperature} onChange={(event) => update("temperature", Number(event.target.value))} className="h-1.5 flex-1 cursor-pointer appearance-none rounded-full bg-ink-900/10 accent-clay-500" />
                  <span className="w-10 text-right font-mono text-[12px] text-ink-700">{Number(form.temperature).toFixed(2)}</span>
                </div>
              </div>
            </div>
            <p className="mt-2 text-[10px] leading-relaxed text-ink-400">
              也可以使用环境变量：在项目根目录 <code className="font-mono">.env</code> 中设置 <code className="font-mono">DEEPSEEK_API_KEY=...</code> 并重启后端。环境变量优先于设置页保存的 Key；两种方式都不会把明文返回给浏览器。
            </p>
          </section>

          <section className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <p className="eyebrow">运行与预算</p>
                <h2 className="mt-1 font-display text-lg text-ink-900">时延、Mock 与默认预算</h2>
              </div>
              <SlidersHorizontal className="h-4 w-4 text-ink-300" />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="mock-latency">Mock 单步延迟（毫秒）</label>
                <input id="mock-latency" type="number" min={0} max={5000} className="input" value={form.mock_latency_ms} onChange={(event) => update("mock_latency_ms", Number(event.target.value))} />
                <p className="mt-1 text-[10px] text-ink-400">用于让步骤时间线可见；测试环境建议 0。</p>
              </div>
              <div>
                <label className="label" htmlFor="latency-budget">任务时延预算（毫秒）</label>
                <input id="latency-budget" type="number" min={1000} max={600000} className="input" value={form.latency_budget_ms} onChange={(event) => update("latency_budget_ms", Number(event.target.value))} />
                <p className="mt-1 text-[10px] text-ink-400">效率指标以此时延预算为分母。</p>
              </div>
              <div>
                <label className="label" htmlFor="default-budget">默认营销预算（元）</label>
                <input id="default-budget" type="number" min={0} className="input" value={form.default_budget} onChange={(event) => update("default_budget", Number(event.target.value))} />
              </div>
              <div>
                <label className="label" htmlFor="default-compute">默认算力预算（元）</label>
                <input id="default-compute" type="number" min={0} step={0.01} className="input" value={form.default_compute_budget} onChange={(event) => update("default_compute_budget", Number(event.target.value))} />
              </div>
            </div>
          </section>

          <section className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <p className="eyebrow">合规词表</p>
                <h2 className="mt-1 font-display text-lg text-ink-900">绝对化用语与敏感词</h2>
              </div>
              <span className="chip">{absoluteText.split("\n").filter(Boolean).length + complianceText.split("\n").filter(Boolean).length} 条</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="absolute-words">绝对化用语（每行一条）</label>
                <textarea id="absolute-words" className="input min-h-[200px] font-mono text-[11px]" value={absoluteText} onChange={(event) => setAbsoluteText(event.target.value)} spellCheck={false} />
              </div>
              <div>
                <label className="label" htmlFor="compliance-words">敏感 / 违规词（每行一条）</label>
                <textarea id="compliance-words" className="input min-h-[200px] font-mono text-[11px]" value={complianceText} onChange={(event) => setComplianceText(event.target.value)} spellCheck={false} />
              </div>
            </div>
            <p className="mt-2 text-[10px] leading-relaxed text-ink-400">
              合规评分按命中词逐条扣分：绝对化 8 分、敏感词 15 分、夸大承诺 12 分、价格不一致 20 分；每次运行都会保存命中证据与字段位置。
            </p>
          </section>
        </div>

        <div className="space-y-4 xl:col-span-5">
          <section className="card p-4 xl:sticky xl:top-24">
            <div className="mb-3">
              <p className="eyebrow">评分权重</p>
              <h2 className="mt-1 font-display text-lg text-ink-900">默认总分公式</h2>
              <p className="mt-1 text-[10px] leading-relaxed text-ink-400">这里修改的是新任务的默认权重；单次运行可在详情页单独调整并重算。</p>
            </div>
            <WeightEditor weights={form.weights} onChange={(weights) => update("weights", weights)} />
            <div className="mt-3 rounded-lg bg-ink-900/[0.03] px-3 py-2 font-mono text-[10px] leading-relaxed text-ink-500">
              总分 = {Object.entries(form.weights).map(([key, value]) => `${(value * 100).toFixed(0)}%×${{ goal_completion: "目标", marketing_quality: "营销", personalization: "个性", diversity: "多样", compliance: "合规", efficiency: "效率", stability: "稳定", cost_control: "成本" }[key] ?? key}`).join(" + ")}
            </div>
          </section>

          <section className="card p-4">
            <p className="eyebrow mb-2">环境信息</p>
            <div className="space-y-2 text-[11px]">
              {[
                { icon: Database, label: "数据库", value: meta.health?.database ?? "—" },
                { icon: Server, label: "后端版本", value: meta.health?.version ?? "—" },
                { icon: UsersIcon, label: "用户 / 商品", value: `${meta.health?.counts.users ?? 0} / ${meta.health?.counts.products ?? 0}` },
                { icon: BotIcon, label: "智能体 / 目标", value: `${meta.health?.counts.agents ?? 0} / ${meta.health?.counts.goals ?? 0}` },
              ].map((item) => {
                const Icon = item.icon;
                return (
                  <div key={item.label} className="flex items-center justify-between gap-2 rounded-lg bg-ink-900/[0.03] px-2.5 py-2">
                    <span className="inline-flex items-center gap-1.5 text-ink-400"><Icon className="h-3 w-3" />{item.label}</span>
                    <span className="font-mono text-ink-700">{item.value}</span>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 rounded-lg border border-ink-900/[0.06] px-3 py-2 text-[10px] leading-relaxed text-ink-400">
              本项目为模拟环境：不接真实支付、不真实下单、不发送真实营销消息。DeepSeek 调用仅用于演示可插拔模型接口。
            </div>
          </section>
        </div>
      </div>

      <div className="mt-4 flex justify-end">
        <button type="button" className="btn-primary" onClick={save} disabled={saving}>
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          {saving ? "保存中…" : "保存全部设置"}
        </button>
      </div>
    </div>
  );
}

function UsersIcon({ className }: { className?: string }) {
  return <Sparkles className={className} />;
}

function BotIcon({ className }: { className?: string }) {
  return <Server className={className} />;
}
