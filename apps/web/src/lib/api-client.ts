export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class KivoApiError extends Error {
  code: string;
  status: number;
  correlationId?: string;
  retryable: boolean;

  constructor(opts: {
    code: string;
    message: string;
    status: number;
    correlationId?: string;
    retryable?: boolean;
  }) {
    super(opts.message);
    this.code = opts.code;
    this.status = opts.status;
    this.correlationId = opts.correlationId;
    this.retryable = opts.retryable ?? false;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { token?: string | null } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  const reqHeaders = new Headers(headers);
  if (!(rest.body instanceof FormData) && !reqHeaders.has("Content-Type")) {
    reqHeaders.set("Content-Type", "application/json");
  }
  if (token) {
    reqHeaders.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: reqHeaders,
    cache: "no-store",
  });

  if (!res.ok) {
    let code = "HTTP_ERROR";
    let message = `Request failed (${res.status})`;
    let correlationId: string | undefined;
    let retryable = false;
    try {
      const payload = await res.json();
      if (payload?.error) {
        code = payload.error.code ?? code;
        message = payload.error.message ?? message;
        correlationId = payload.error.correlation_id;
        retryable = Boolean(payload.error.retryable);
      }
    } catch {
      // ignore non-JSON body
    }
    throw new KivoApiError({ code, message, status: res.status, correlationId, retryable });
  }

  return res.json() as Promise<T>;
}

export interface WorkspaceDto {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  workspace_type: string;
  visibility: string;
  status: string;
  role: string;
  created_at: string;
  updated_at: string;
}

export interface SourceDto {
  id: string;
  workspace_id: string;
  title: string;
  original_filename: string;
  source_type: string;
  size_bytes: number;
  status: string;
  page_count: number | null;
  extraction_quality: number | null;
  warnings: Array<{ code: string; message: string; page?: number; slide?: number }>;
  created_at: string;
}

export interface SourceSegmentDto {
  id: string;
  ordinal: number;
  segment_type: string;
  content: string;
  page_number: number | null;
  slide_number: number | null;
  section_path: string | null;
  table_index: number | null;
  extraction_quality: number | null;
}

export interface SubjectDto {
  id: string;
  workspace_id: string;
  title: string;
  course_code: string | null;
  level: string;
  goal: string;
  target_outcome: string | null;
  preferred_language: string;
  weekly_hours: number | null;
  deadline_at: string | null;
  university_course_mode: boolean;
  source_ids: string[];
  status: string;
  created_at: string;
}

export interface TopicDto {
  id: string;
  parent_id: string | null;
  label: string;
  description: string | null;
  sort_order: number;
  provenance: string;
  is_inferred: boolean;
  syllabus_importance: number | null;
  source_segment_ids: string[];
}

export interface CitationDto {
  tag: string;
  segment_id: string;
  source_id: string;
  source_title: string;
  page_number: number | null;
  slide_number: number | null;
  section_path: string | null;
  location_label: string;
  excerpt: string;
}

export interface DueReviewDto {
  id: string;
  subject_id: string;
  topic_id: string;
  topic_label: string;
  interval_days: number;
  due_at: string;
  reason: string;
  status: string;
  scheduler_rule_version: string;
}

export interface StudioArtifactDto<T = Record<string, unknown>> {
  id: string;
  workspace_id: string;
  artifact_type: "research_brief" | "insight_analysis" | "case_memo" | string;
  title: string;
  content_markdown: string;
  source_ids: string[];
  is_ai_assisted: boolean;
  metadata: T;
  created_at: string;
  updated_at: string;
}

export interface ResearchMatrixRow {
  source_tag: string;
  source_title: string;
  location_label: string;
  segment_id: string;
  finding: string;
  caveat: string;
}

export interface ResearchBriefMeta {
  question: string;
  population?: string | null;
  criteria?: string | null;
  evidence_status: string;
  summary: string;
  agreement: string[];
  contradictions: string[];
  evidence_gaps: string[];
  matrix_rows: ResearchMatrixRow[];
  citations: CitationDto[];
  invalid_citation_tags_stripped: string[];
}

export interface InsightColumnProfile {
  name: string;
  type: "numeric" | "text" | "date" | "mixed";
  non_null: number;
  missing_count: number;
  missing_pct: number;
  unique_count: number;
  min: number | null;
  max: number | null;
  mean: number | null;
  median: number | null;
  outliers: number;
  top_values: Array<{ value: string; count: number }>;
}

export interface InsightAnalysisMeta {
  filename: string;
  row_count: number;
  column_count: number;
  duplicate_rows: number;
  missing_pct: number;
  truncated: boolean;
  columns: InsightColumnProfile[];
  caveats: string[];
  preview_rows: Array<Record<string, string>>;
  ai_summary: string;
}

export interface CaseScenarioResult {
  name: string;
  revenue: number;
  cost: number;
  net_value: number;
  margin_pct: number | null;
  probability: number;
}

export interface CaseMemoMeta {
  problem_statement: string;
  framework: string;
  framework_rationale: string;
  unit_label: string;
  assumptions: string[];
  scenarios: CaseScenarioResult[];
  expected_value: number | null;
  issue_tree: string[];
  blind_spots: string[];
  tradeoffs: string[];
  recommendation: string;
  evidence_status: string;
  citations: CitationDto[];
  invalid_citation_tags_stripped: string[];
}

export interface AgentTraceStep {
  node: string;
  tool: string;
  summary: string;
  result_count: number;
  latency_ms: number;
}

export interface AgentMessageDto {
  role: "user" | "assistant";
  content: string;
  response_type?: string;
  intent?: string;
  sub_queries?: string[];
  retries?: number;
  evidence_grade?: string;
  evidence_status?: string;
  groundedness?: number;
  citations?: CitationDto[];
  invalid_citation_tags_stripped?: string[];
  trace?: AgentTraceStep[];
  latency_ms?: number;
  created_at: string;
}

export interface AgentThreadSummaryDto {
  id: string;
  workspace_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface AgentThreadDetailDto extends AgentThreadSummaryDto {
  messages: AgentMessageDto[];
}
