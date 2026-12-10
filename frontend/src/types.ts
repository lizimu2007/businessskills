export type Status = "pending" | "running" | "success" | "failed" | "degraded";

export type WeightKey =
  | "goal_completion"
  | "marketing_quality"
  | "personalization"
  | "diversity"
  | "compliance"
  | "efficiency"
  | "stability"
  | "cost_control";

export type Weights = Record<WeightKey, number>;

export const WEIGHT_KEYS: WeightKey[] = [
  "goal_completion",
  "marketing_quality",
  "personalization",
  "diversity",
  "compliance",
  "efficiency",
  "stability",
  "cost_control",
];

export const WEIGHT_LABELS: Record<WeightKey, string> = {
  goal_completion: "目标达成",
  marketing_quality: "营销质量",
  personalization: "个性化",
  diversity: "多样性",
  compliance: "合规",
  efficiency: "效率",
  stability: "稳定性",
  cost_control: "成本控制",
};

export const DEFAULT_WEIGHTS: Weights = {
  goal_completion: 0.2,
  marketing_quality: 0.2,
  personalization: 0.15,
  diversity: 0.1,
  compliance: 0.1,
  efficiency: 0.1,
  stability: 0.1,
  cost_control: 0.05,
};

export interface Health {
  status: string;
  app: string;
  version: string;
  time: number;
  database: string;
  model_mode: "mock" | "deepseek";
  deepseek_configured: boolean;
  counts: Record<string, number>;
}

export interface UserProfile {
  id: string;
  name_masked: string;
  gender: string;
  age: number;
  city: string;
  city_tier: string;
  lifecycle_stage: string;
  preferred_categories: string[];
  price_band: string;
  activity_score: number;
  orders_count: number;
  total_spend: number;
  avg_order_value: number;
  last_active_days: number;
  tags: string[];
  demographics: Record<string, unknown>;
  behavior_summary: string;
  orders: Array<Record<string, unknown>>;
  reviews: Array<Record<string, unknown>>;
  phone_masked: string;
  email_masked: string;
  consent_marketing: boolean;
  created_at: number;
}

export interface Product {
  id: string;
  title: string;
  brand: string;
  category: string;
  sub_category: string;
  sku: string;
  price: number;
  original_price: number;
  cost: number | null;
  stock: number;
  rating: number;
  review_count: number;
  selling_points: string[];
  attributes: Record<string, unknown>;
  target_audience: string[];
  comment_summary: string;
  review_samples: Array<Record<string, unknown>>;
  accent: string;
  created_at: number;
}

export interface AgentDefinition {
  id: string;
  key: string;
  name: string;
  version: number;
  description: string;
  category: string;
  enabled: boolean;
  is_builtin: boolean;
  handler_key: string;
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  system_prompt: string;
  prompt_template: string;
  model_mode: "inherit" | "mock" | "deepseek";
  temperature: number;
  timeout_seconds: number;
  max_retries: number;
  tools: string[];
  owner_note: string;
  simulate_failure: "none" | "error" | "timeout" | "invalid_schema";
  created_at: number;
  updated_at: number;
}

export interface AgentVersion {
  id: string;
  agent_id: string;
  version: number;
  snapshot: Record<string, unknown>;
  note: string;
  created_at: number;
}

export interface AgentTestResponse {
  ok: boolean;
  provider: string;
  model: string;
  fallback: boolean;
  fallback_reason: string;
  latency_ms: number;
  tokens: number;
  cost: number;
  output: Record<string, unknown>;
  schema_valid: boolean;
  schema_errors: string[];
  logs: LogLine[];
  error: string;
}

export interface GoalTemplate {
  id: string;
  key: string;
  name: string;
  description: string;
  purpose: string;
  icon: string;
  default_pipeline: PipelineStep[];
  required_inputs: string[];
  deliverables: string[];
  weight_template: Partial<Weights>;
  is_builtin: boolean;
  created_at: number;
}

export interface PipelineStep {
  agent_key: string;
  label?: string;
  critical?: boolean;
  timeout_seconds?: number;
  max_retries?: number;
  step_key?: string;
  agent_name?: string;
  agent_id?: string;
  agent_version?: number;
}

export interface LogLine {
  ts: number;
  level: string;
  message: string;
}

export interface StepRun {
  id: string;
  run_id: string;
  step_index: number;
  step_key: string;
  agent_id: string | null;
  agent_key: string;
  agent_name: string;
  agent_version: number;
  label: string;
  critical: boolean;
  status: Status;
  progress: number;
  attempts: number;
  max_retries: number;
  started_at: number | null;
  finished_at: number | null;
  latency_ms: number;
  tokens: number;
  cost: number;
  input_snapshot: Record<string, unknown>;
  output: Record<string, unknown>;
  prompt_preview: string;
  logs: LogLine[];
  error: string;
  degraded: boolean;
  fallback_reason: string;
  model_used: string;
  created_at: number;
}

export interface TaskRun {
  id: string;
  goal_key: string;
  goal_name: string;
  status: Status;
  progress: number;
  input_snapshot: Record<string, any>;
  pipeline_snapshot: PipelineStep[];
  weights: Weights;
  user_id: string | null;
  product_id: string | null;
  channel: string;
  tone: string;
  budget: number;
  compute_budget: number;
  copies_count: number;
  model_mode_requested: string;
  model_mode_used: string;
  started_at: number | null;
  finished_at: number | null;
  total_latency_ms: number;
  total_tokens: number;
  total_cost: number;
  score_total: number | null;
  degraded_steps: number;
  failed_steps: number;
  error_message: string;
  created_at: number;
}

export interface Deduction {
  reason: string;
  points: number;
  evidence?: string;
}

export interface ScoreComponent {
  key: WeightKey | string;
  label: string;
  score: number;
  weight: number;
  weighted: number;
  formula: string;
  inputs: Record<string, any>;
  deductions: Deduction[];
  evidence: Array<Record<string, any>>;
}

export interface ScoreCard {
  id: string;
  run_id: string;
  step_id: string | null;
  scope: "task" | "step";
  total: number;
  grade: string;
  weights: Record<string, number>;
  components: ScoreComponent[];
  formula_version: string;
  explanation: string;
  created_at: number;
}

export interface MetricRecord {
  id: string;
  run_id: string;
  step_id: string | null;
  scope: string;
  key: string;
  label: string;
  score: number;
  weight: number;
  formula: string;
  inputs: Record<string, any>;
  deductions: Deduction[];
  evidence: Array<Record<string, any>>;
  created_at: number;
}

export interface RunDetail extends TaskRun {
  steps: StepRun[];
  scorecard: ScoreCard | null;
  metrics: MetricRecord[];
}

export interface StepListResponse {
  items: StepRun[];
  scorecards: ScoreCard[];
}

export interface ScoreResponse {
  scorecard: ScoreCard | null;
  metrics: MetricRecord[];
  step_cards: ScoreCard[];
  formula_version: string;
}

export interface RunListResponse {
  items: TaskRun[];
  total: number;
  limit: number;
  offset: number;
}

export interface UserListResponse {
  items: UserProfile[];
  total: number;
  limit: number;
  offset: number;
}

export interface ProductListResponse {
  items: Product[];
  total: number;
  limit: number;
  offset: number;
}

export interface ImportResult {
  imported: number;
  skipped: number;
  errors: string[];
  preview: Array<Record<string, unknown>>;
}

export interface Settings {
  model_mode: "mock" | "deepseek";
  deepseek_model: string;
  deepseek_base_url: string;
  deepseek_configured: boolean;
  deepseek_api_key_set: boolean;
  deepseek_api_key_hint: string;
  deepseek_key_source: "env" | "settings" | "none";
  temperature: number;
  mock_latency_ms: number;
  default_budget: number;
  default_compute_budget: number;
  latency_budget_ms: number;
  weights: Weights;
  compliance_words: string[];
  absolute_words: string[];
  channels: string[];
  tones: string[];
  updated_at: number | null;
}

export interface DeepSeekTestResult {
  ok: boolean;
  model: string;
  latency_ms: number;
  message: string;
}

export interface CompareComponent {
  key: string;
  label: string;
  base_score: number;
  target_score: number;
  delta: number;
  base_weight: number;
  target_weight: number;
}

export interface CompareStepLatency {
  step_key: string;
  label: string;
  base_latency_ms: number;
  target_latency_ms: number;
  delta_ms: number;
  base_status: string;
  target_status: string;
}

export interface RunCompare {
  base: RunDetail;
  target: RunDetail;
  component_diff: CompareComponent[];
  total_diff: number;
  step_latency_diff: CompareStepLatency[];
}

export interface RunCreatePayload {
  goal_key: string;
  user_id: string;
  product_id: string;
  channel: string;
  tone: string;
  budget: number;
  compute_budget: number;
  copies_count: number;
  pipeline?: PipelineStep[];
  weights?: Partial<Weights>;
}

export const STATUS_LABELS: Record<Status, string> = {
  pending: "排队中",
  running: "执行中",
  success: "成功",
  degraded: "降级完成",
  failed: "失败",
};

export const GRADE_LABELS: Record<string, string> = {
  S: "卓越",
  A: "优秀",
  B: "良好",
  C: "合格",
  D: "待改进",
};
