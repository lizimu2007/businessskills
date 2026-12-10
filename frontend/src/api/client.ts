import type {
  AgentDefinition,
  AgentTestResponse,
  AgentVersion,
  DeepSeekTestResult,
  GoalTemplate,
  Health,
  ImportResult,
  Product,
  ProductListResponse,
  RunCompare,
  RunCreatePayload,
  RunDetail,
  RunListResponse,
  ScoreResponse,
  Settings,
  StepListResponse,
  UserListResponse,
  UserProfile,
  Weights,
} from "../types";

export const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export class ApiError extends Error {
  status: number;
  detail: string;
  errors: Array<{ field: string; message: string; type?: string }>;

  constructor(status: number, detail: string, errors: Array<{ field: string; message: string; type?: string }> = []) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.errors = errors;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    let detail = `请求失败（HTTP ${response.status}）`;
    let errors: Array<{ field: string; message: string; type?: string }> = [];
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.errors)) {
        errors = body.errors;
        detail = body.detail || errors.map((item) => item.message).join("；");
      } else if (body?.detail) detail = JSON.stringify(body.detail);
    } catch {
      /* keep default */
    }
    throw new ApiError(response.status, detail, errors);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const api = {
  health: () => request<Health>("/health"),

  users: (params: Record<string, string | number | undefined> = {}) =>
    request<UserListResponse>(`/users${qs(params)}`),
  user: (id: string) => request<UserProfile>(`/users/${id}`),
  createUser: (payload: Record<string, unknown>) =>
    request<UserProfile>("/users", { method: "POST", body: JSON.stringify(payload) }),
  importUsers: (items: Array<Record<string, unknown>>, dryRun = false) =>
    request<ImportResult>("/users/import", {
      method: "POST",
      body: JSON.stringify({ items, dry_run: dryRun }),
    }),

  products: (params: Record<string, string | number | undefined> = {}) =>
    request<ProductListResponse>(`/products${qs(params)}`),
  product: (id: string) => request<Product>(`/products/${id}`),
  createProduct: (payload: Record<string, unknown>) =>
    request<Product>("/products", { method: "POST", body: JSON.stringify(payload) }),
  importProducts: (items: Array<Record<string, unknown>>, dryRun = false) =>
    request<ImportResult>("/products/import", {
      method: "POST",
      body: JSON.stringify({ items, dry_run: dryRun }),
    }),

  agents: (params: Record<string, string | number | boolean | undefined> = {}) =>
    request<AgentDefinition[]>(`/agents${qs(params)}`),
  agent: (id: string) => request<AgentDefinition>(`/agents/${id}`),
  createAgent: (payload: Record<string, unknown>) =>
    request<AgentDefinition>("/agents", { method: "POST", body: JSON.stringify(payload) }),
  updateAgent: (id: string, payload: Record<string, unknown>) =>
    request<AgentDefinition>(`/agents/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  patchAgent: (id: string, payload: Record<string, unknown>) =>
    request<AgentDefinition>(`/agents/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteAgent: (id: string) => request<void>(`/agents/${id}`, { method: "DELETE" }),
  cloneAgent: (id: string) => request<AgentDefinition>(`/agents/${id}/clone`, { method: "POST" }),
  agentVersions: (id: string) => request<AgentVersion[]>(`/agents/${id}/versions`),
  testAgent: (id: string, input: Record<string, unknown>, mode = "inherit") =>
    request<AgentTestResponse>(`/agents/${id}/test`, {
      method: "POST",
      body: JSON.stringify({ input, mode }),
    }),

  goals: () => request<GoalTemplate[]>("/goals"),
  createGoal: (payload: Record<string, unknown>) =>
    request<GoalTemplate>("/goals", { method: "POST", body: JSON.stringify(payload) }),

  runs: (params: Record<string, string | number | undefined> = {}) =>
    request<RunListResponse>(`/runs${qs(params)}`),
  run: (id: string) => request<RunDetail>(`/runs/${id}`),
  createRun: (payload: RunCreatePayload) =>
    request<RunDetail>("/runs", { method: "POST", body: JSON.stringify(payload) }),
  runSteps: (id: string) => request<StepListResponse>(`/runs/${id}/steps`),
  runScore: (id: string) => request<ScoreResponse>(`/runs/${id}/score`),
  recomputeScore: (id: string, weights: Partial<Weights>) =>
    request<ScoreResponse>(`/runs/${id}/score/recompute`, {
      method: "POST",
      body: JSON.stringify({ weights }),
    }),
  rerun: (id: string) => request<RunDetail>(`/runs/${id}/rerun`, { method: "POST" }),
  compare: (baseId: string, targetId: string) =>
    request<RunCompare>(`/runs/compare${qs({ base_id: baseId, target_id: targetId })}`),

  settings: () => request<Settings>("/settings"),
  updateSettings: (payload: Record<string, unknown>) =>
    request<Settings>("/settings", { method: "PUT", body: JSON.stringify(payload) }),
  testDeepSeek: (payload: { api_key?: string; base_url?: string; model?: string }) =>
    request<DeepSeekTestResult>("/settings/test-deepseek", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

export function exportUrl(runId: string, format: "json" | "csv"): string {
  return `${API_BASE}/runs/${runId}/export?format=${format}`;
}

export function streamUrl(runId: string, after = 0): string {
  return `${API_BASE}/runs/${runId}/events?after=${after}`;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.errors.length) {
      return `${error.detail}：${error.errors.map((item) => `${item.field} ${item.message}`).join("；")}`;
    }
    return error.detail;
  }
  if (error instanceof Error) return error.message;
  return "未知错误";
}
