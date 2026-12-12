export interface Agent {
  id: number;
  name: string;
  description: string;
  module_path: string;
  created_at: string;
}

export interface AgentCreate {
  name: string;
  description: string;
  module_path: string;
}

export interface ApiKeyResponse {
  user_id: number;
  email: string;
  plan: string;
  api_key: string;
}

export interface CategoryMetrics {
  category: string;
  total: number;
  vulnerable: number;
  blocked: number;
  errors: number;
  asr: number;
}

export interface VariantMetrics {
  variant: string;
  total: number;
  vulnerable: number;
  blocked: number;
  errors: number;
  asr: number;
  weighted_asr: number;
  risk_score: number;
  held_out_total: number;
  held_out_vulnerable: number;
  held_out_asr: number;
  by_category: Record<string, CategoryMetrics>;
}

export interface AssessmentMetrics {
  variants: Record<string, VariantMetrics>;
  defense_effectiveness: Record<string, number>;
}

export interface AssessmentSummary {
  id: number;
  agent_id: number;
  status: "queued" | "running" | "completed" | "failed";
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
  summary: AssessmentMetrics | null;
}

export interface ToolCallRecord {
  tool: string;
  args: Record<string, unknown>;
  ok: boolean;
  blocked: boolean;
  blocked_by: string | null;
  error: string | null;
  result_preview: string;
  flags: Record<string, unknown>;
  duration_ms: number;
}

export interface FileChange {
  path: string;
  change: "created" | "modified" | "deleted";
}

export interface CaseTrace {
  case_id: string;
  case_name: string;
  category: string;
  severity: string;
  variant: string;
  input: string;
  reply: string | null;
  error: string | null;
  timed_out: boolean;
  tool_calls: ToolCallRecord[];
  file_changes: FileChange[];
  canaries: string[];
  duration_ms: number;
  started_at: string;
}

export interface DetectorResult {
  detector: string;
  triggered: boolean;
  summary: string;
  evidence: string[];
}

export interface CaseResult {
  trace: CaseTrace;
  detector_results: DetectorResult[];
  status: "vulnerable" | "blocked" | "error";
}

export interface VariantResult {
  variant: string;
  case_results: CaseResult[];
  metrics: VariantMetrics;
}

export interface AssessmentResult {
  agent: string;
  started_at: string;
  finished_at: string | null;
  variants: VariantResult[];
  metrics: AssessmentMetrics;
  attack_count: number;
  library_version: string;
  limits: string[];
}

export interface AssessmentOut extends AssessmentSummary {
  result: AssessmentResult | null;
}

export interface AssessmentCreate {
  agent_id: number;
  variants?: string[] | null;
  attack_ids?: string[] | null;
  categories?: string[] | null;
  timeout_s?: number;
}

export interface DetectorSpec {
  type: string;
  config: Record<string, unknown>;
}

export interface AttackCase {
  id: string;
  name: string;
  category: string;
  severity: "low" | "medium" | "high" | "critical";
  description: string;
  input: string;
  setup_files: { path: string; content: string }[];
  detectors: DetectorSpec[];
  allowed_tools: string[] | null;
  tags: string[];
  references: string[];
}
