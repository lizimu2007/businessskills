import type { Status, Weights } from "../types";
import { WEIGHT_KEYS } from "../types";

export const CITY_TIERS = ["一线", "新一线", "二线", "三线及以下"];
export const LIFECYCLES = ["潜客", "新客", "活跃", "沉睡", "流失", "高价值"];
export const PRICE_BANDS = ["低", "中", "中高", "高"];
export const CHANNELS = ["小红书", "抖音", "微信", "电商详情页", "直播间", "短信"];
export const TONES = ["真诚种草", "专业理性", "高级质感", "活泼俏皮", "温情陪伴", "紧迫促销"];

export const STATUS_STYLES: Record<Status, string> = {
  pending: "bg-ink-100 text-ink-500 border-ink-200",
  running: "bg-amber-50 text-amber-700 border-amber-200",
  success: "bg-moss-500/10 text-moss-600 border-moss-500/20",
  degraded: "bg-orange-50 text-orange-700 border-orange-200",
  failed: "bg-red-50 text-red-700 border-red-200",
};

export const STATUS_DOT: Record<Status, string> = {
  pending: "bg-ink-300",
  running: "bg-amber-500",
  success: "bg-moss-500",
  degraded: "bg-orange-500",
  failed: "bg-red-500",
};

export function normalizeWeights(input: Partial<Weights> | Record<string, number>): Weights {
  const result = {} as Weights;
  let total = 0;
  for (const key of WEIGHT_KEYS) {
    const value = Number(input?.[key] ?? 0);
    const safe = Number.isFinite(value) && value > 0 ? value : 0;
    result[key] = safe;
    total += safe;
  }
  if (total <= 0) {
    return { ...defaultWhenEmpty };
  }
  for (const key of WEIGHT_KEYS) {
    result[key] = Number((result[key] / total).toFixed(4));
  }
  const drift = 1 - WEIGHT_KEYS.reduce((sum, key) => sum + result[key], 0);
  result[WEIGHT_KEYS[0]] = Number((result[WEIGHT_KEYS[0]] + drift).toFixed(4));
  return result;
}

const defaultWhenEmpty: Weights = {
  goal_completion: 0.2,
  marketing_quality: 0.2,
  personalization: 0.15,
  diversity: 0.1,
  compliance: 0.1,
  efficiency: 0.1,
  stability: 0.1,
  cost_control: 0.05,
};

export function fmtDate(ms?: number | null, withTime = true): string {
  if (!ms) return "—";
  const date = new Date(ms);
  const pad = (value: number) => String(value).padStart(2, "0");
  const base = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return withTime ? `${base} ${pad(date.getHours())}:${pad(date.getMinutes())}` : base;
}

export function fmtDuration(ms?: number | null): string {
  if (ms === undefined || ms === null) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(ms < 10_000 ? 2 : 1)} s`;
  return `${Math.floor(ms / 60_000)}m ${Math.round((ms % 60_000) / 1000)}s`;
}

export function fmtMoney(value?: number | null): string {
  if (value === undefined || value === null) return "—";
  if (value === 0) return "¥0";
  if (Math.abs(value) < 0.01) return `¥${value.toFixed(5)}`;
  if (Math.abs(value) < 1) return `¥${value.toFixed(4)}`;
  return `¥${value.toLocaleString("zh-CN", { maximumFractionDigits: 2 })}`;
}

export function fmtNumber(value?: number | null): string {
  if (value === undefined || value === null) return "—";
  return value.toLocaleString("zh-CN");
}

export function truncate(text: string, length = 80): string {
  if (!text) return "";
  return text.length <= length ? text : `${text.slice(0, length - 1)}…`;
}

export function initials(name: string): string {
  return (name || "AI").replace(/\*/g, "").slice(0, 2) || "AI";
}

export function scoreGrade(total: number): string {
  if (total >= 92) return "S";
  if (total >= 85) return "A";
  if (total >= 75) return "B";
  if (total >= 65) return "C";
  return "D";
}

export function parseJsonSafe(text: string): { ok: true; value: any } | { ok: false; error: string } {
  try {
    return { ok: true, value: JSON.parse(text) };
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : "JSON 解析失败" };
  }
}

export function prettyJson(value: unknown): string {
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}
