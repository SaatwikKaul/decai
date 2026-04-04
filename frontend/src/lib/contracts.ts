export type AgentName = "router" | "analysis" | "data_prep" | "critic" | "report";
export type ChatRole = "user" | "assistant";
export type InspectorTab = "overview" | "evidence" | "sql" | "history";

export interface SessionSummary {
  id: string;
  title: string;
  datasetName: string;
  lastUpdated: string;
  unread?: boolean;
}

export interface DatasetVersion {
  version: number;
  label: string;
  tableName: string;
  changeSummary: string;
  current?: boolean;
}

export interface DatasetSummary {
  fileName: string;
  rowCount: number;
  columnCount: number;
  sourceTableName: string;
  workingTableName: string;
  workingTableVersion: number;
  metricColumns: string[];
  dimensionColumns: string[];
  timeColumns: string[];
}

export interface QueryResultArtifact {
  resultId: string;
  title: string;
  goal: string;
  sql: string;
  columns: string[];
  previewRows: Array<Record<string, string | number>>;
  previewRowCount: number;
  totalRowCount: number;
  truncated: boolean;
}

export interface EvidenceArtifact {
  id: string;
  title: string;
  kind: "evidence_table" | "chart_payload" | "finding";
  description: string;
  sourceResultId?: string;
  stat?: string;
  columns?: string[];
  previewRows?: Array<Record<string, string | number | null>>;
  totalRowCount?: number;
  sql?: string;
}

export interface SQLTraceRecord {
  resultId: string;
  goal: string;
  sql: string;
  status: "validated" | "succeeded" | "failed";
  targetTable: string;
  rowCount: number;
  columns: string[];
}

export interface TransformationRecord {
  version: number;
  agent: AgentName;
  action: string;
  description: string;
  sourceTableName: string;
  targetTableName: string;
}

export interface HandoffRecord {
  fromAgent: AgentName;
  toAgent: AgentName;
  reason: string;
  turnIndex: number;
  evidenceRefs: string[];
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  agent?: AgentName;
  createdAt: string;
  content: string;
  tables?: QueryResultArtifact[];
  artifacts?: EvidenceArtifact[];
  insights?: string[];
}

export interface WorkspaceViewModel {
  session: SessionSummary;
  sessions: SessionSummary[];
  dataset: DatasetSummary;
  datasetVersions: DatasetVersion[];
  activeAgent: AgentName;
  pendingConfirmation?: string;
  insightSummaries: string[];
  candidateConclusion?: string;
  queryResults: QueryResultArtifact[];
  evidenceArtifacts: EvidenceArtifact[];
  sqlTrace: SQLTraceRecord[];
  transformationHistory: TransformationRecord[];
  handoffHistory: HandoffRecord[];
  conversation: ChatMessage[];
}

export type SelectedArtifactId = `artifact:${string}` | `table:${string}`;

export interface InspectorSelection {
  id: SelectedArtifactId;
  type: "artifact" | "table";
  title: string;
  label: string;
  description: string;
  stat?: string;
  sql?: string;
  columns?: string[];
  previewRows?: Array<Record<string, string | number | null>>;
  totalRowCount?: number;
  sourceResultId?: string;
}

export interface BackendConversationMessage {
  role: ChatRole;
  content: string;
  agent?: AgentName | null;
}

export interface BackendDeterministicFinding {
  finding_id: string;
  kind: "summary" | "trend" | "comparison" | "caveat";
  title: string;
  summary: string;
  source_result_ids?: string[];
  source_sql_goals?: string[];
}

export interface BackendCritiqueNote {
  note_id: string;
  severity: "info" | "warning" | "critical";
  summary: string;
  detail?: string | null;
  source_result_ids?: string[];
  status?: "planned" | "active" | "resolved";
}

export interface BackendSessionSummaryPayload {
  id: string;
  title: string;
  datasetName: string;
  lastUpdated: string;
  unread?: boolean;
}

export interface BackendWorkflowWorkspacePayload {
  session_id: string;
  input?: {
    uploaded_file_name?: string | null;
    user_question?: string;
  };
  data_context?: {
    schema_summary?: {
      row_count?: number;
      column_count?: number;
    } | null;
    dataset_profile?: {
      numeric_columns?: string[];
      categorical_columns?: string[];
      likely_time_columns?: string[];
    } | null;
    source_table_name?: string | null;
    working_table_name?: string | null;
    working_table_version?: number;
  };
  execution?: {
    query_results?: Array<{
      result_id: string;
      goal?: string | null;
      sql: string;
      columns?: string[];
      preview_rows?: Array<Record<string, string | number>>;
      preview_row_count?: number;
      total_row_count?: number;
      truncated?: boolean;
      title?: string | null;
    }>;
    evidence_tables?: Array<{
      title: string;
      description?: string | null;
      source_result_id?: string | null;
      columns?: string[];
      rows?: Array<Record<string, string | number>>;
    }>;
    chart_outputs?: Array<{
      title: string;
      description?: string | null;
      source_result_id?: string | null;
    }>;
    deterministic_findings?: BackendDeterministicFinding[];
    critique_notes?: BackendCritiqueNote[];
    insight_summaries?: string[];
    candidate_conclusion?: string | null;
    sql_query_history?: Array<{
      result_id?: string | null;
      goal?: string | null;
      sql: string;
      status: "validated" | "succeeded" | "failed";
      target_table?: string | null;
      row_count?: number | null;
      columns?: string[];
    }>;
    transformation_history?: Array<{
      version: number;
      agent: AgentName;
      action: string;
      description: string;
      source_table_name: string;
      target_table_name: string;
    }>;
  };
  conversation?: {
    messages?: BackendConversationMessage[];
  };
  runtime?: {
    active_agent?: AgentName | null;
    handoff_history?: Array<{
      from_agent: AgentName;
      to_agent: AgentName;
      reason: string;
      turn_index: number;
      evidence_refs?: string[];
    }>;
  };
  pending_confirmation?: {
    prompt?: string;
  } | null;
}

export interface BackendWorkspaceEnvelope {
  session?: BackendSessionSummaryPayload;
  sessions?: BackendSessionSummaryPayload[];
  workspace: BackendWorkflowWorkspacePayload;
}
