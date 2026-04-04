import {
  BackendWorkspaceEnvelope,
  BackendWorkflowWorkspacePayload,
  EvidenceArtifact,
  QueryResultArtifact,
  SessionSummary,
  WorkspaceViewModel,
} from "@/lib/contracts";

function deriveSessionTitle(question?: string, fallback = "Untitled workspace") {
  if (!question) {
    return fallback;
  }

  const trimmed = question.trim();

  if (!trimmed) {
    return fallback;
  }

  return trimmed.length > 56 ? `${trimmed.slice(0, 53)}...` : trimmed;
}

function isWorkspaceViewModel(value: unknown): value is WorkspaceViewModel {
  if (!value || typeof value !== "object") {
    return false;
  }

  const candidate = value as Partial<WorkspaceViewModel>;

  return Boolean(candidate.session && candidate.dataset && Array.isArray(candidate.conversation));
}

function adaptEvidenceArtifacts(
  payload: BackendWorkflowWorkspacePayload
): EvidenceArtifact[] {
  const evidenceTables =
    payload.execution?.evidence_tables?.map((table, index) => ({
      id: table.source_result_id ? `evidence-${table.source_result_id}` : `evidence-${index + 1}`,
      title: table.title,
      kind: "evidence_table" as const,
      description: table.description ?? "Deterministic evidence generated from the current workspace.",
      sourceResultId: table.source_result_id ?? undefined,
      stat: table.rows?.length ? `${table.rows.length} rows` : undefined,
      columns: table.columns ?? [],
      previewRows: table.rows ?? [],
      totalRowCount: table.rows?.length ?? 0,
    })) ?? [];

  const chartArtifacts =
    payload.execution?.chart_outputs?.map((chart, index) => ({
      id: chart.source_result_id ? `chart-${chart.source_result_id}` : `chart-${index + 1}`,
      title: chart.title,
      kind: "chart_payload" as const,
      description: chart.description ?? "Chart payload generated for downstream rendering.",
      sourceResultId: chart.source_result_id ?? undefined,
      sql: payload.execution?.query_results?.find(
        (result) => result.result_id === chart.source_result_id,
      )?.sql,
    })) ?? [];

  const findingArtifacts =
    payload.execution?.deterministic_findings?.map((finding) => ({
      id: `finding-${finding.finding_id}`,
      title: finding.title,
      kind: "finding" as const,
      description: finding.summary,
      sourceResultId: finding.source_result_ids?.[0] ?? undefined,
      stat: finding.kind,
      sql: payload.execution?.query_results?.find(
        (result) => result.result_id === finding.source_result_ids?.[0],
      )?.sql,
    })) ?? [];

  return [...evidenceTables, ...chartArtifacts, ...findingArtifacts];
}

function adaptQueryResults(
  payload: BackendWorkflowWorkspacePayload
): QueryResultArtifact[] {
  return (
    payload.execution?.query_results?.map((result, index) => ({
      resultId: result.result_id,
      title: result.title ?? result.goal ?? `Query result ${index + 1}`,
      goal: result.goal ?? "Query result",
      sql: result.sql,
      columns: result.columns ?? [],
      previewRows: result.preview_rows ?? [],
      previewRowCount: result.preview_row_count ?? result.preview_rows?.length ?? 0,
      totalRowCount: result.total_row_count ?? result.preview_rows?.length ?? 0,
      truncated: result.truncated ?? false,
    })) ?? []
  );
}

function adaptInsightSummaries(payload: BackendWorkflowWorkspacePayload): string[] {
  const summaries = [
    ...(payload.execution?.deterministic_findings?.map((finding) => finding.summary) ?? []),
    ...(payload.execution?.insight_summaries ?? []),
  ];

  return Array.from(new Set(summaries.filter(Boolean)));
}

function buildSession(
  payload: BackendWorkflowWorkspacePayload,
  envelope?: BackendWorkspaceEnvelope
): SessionSummary {
  if (envelope?.session) {
    return envelope.session;
  }

  return {
    id: payload.session_id,
    title: deriveSessionTitle(payload.input?.user_question, "Analytical workspace"),
    datasetName: payload.input?.uploaded_file_name ?? "local.csv",
    lastUpdated: "Live",
  };
}

function buildSessions(
  session: SessionSummary,
  envelope?: BackendWorkspaceEnvelope
): SessionSummary[] {
  return envelope?.sessions?.length ? envelope.sessions : [session];
}

function adaptConversation(
  payload: BackendWorkflowWorkspacePayload,
  queryResults: QueryResultArtifact[],
  evidenceArtifacts: EvidenceArtifact[],
  insightSummaries: string[]
) {
  const latestAssistantIndex = (payload.conversation?.messages ?? []).reduce(
    (latestIndex, message, index) =>
      message.role === "assistant" ? index : latestIndex,
    -1
  );

  return (
    payload.conversation?.messages?.map((message, index) => {
      const isLatestAssistant = index === latestAssistantIndex && message.role === "assistant";
      const latestStructuredTable =
        queryResults.at(-1) ?? buildTableFromLatestEvidenceArtifact(evidenceArtifacts);
      return {
        id: `message-${index + 1}`,
        role: message.role,
        agent: message.agent ?? undefined,
        createdAt: isLatestAssistant ? "Just now" : "",
        content: stripMarkdownTableFromContent(message.content),
        tables: isLatestAssistant && latestStructuredTable ? [latestStructuredTable] : undefined,
        artifacts:
          isLatestAssistant && evidenceArtifacts.length
            ? evidenceArtifacts.slice(-3)
            : undefined,
        insights:
          isLatestAssistant && insightSummaries.length
            ? insightSummaries.slice(0, 3)
            : undefined,
      };
    }) ?? []
  );
}

function buildTableFromLatestEvidenceArtifact(
  evidenceArtifacts: EvidenceArtifact[]
): QueryResultArtifact | undefined {
  const latestEvidenceTable = [...evidenceArtifacts]
    .reverse()
    .find((artifact) => artifact.kind === "evidence_table" && artifact.columns?.length && artifact.previewRows?.length);

  if (!latestEvidenceTable || !latestEvidenceTable.columns || !latestEvidenceTable.previewRows) {
    return undefined;
  }

  return {
    resultId: latestEvidenceTable.sourceResultId ?? `artifact-table-${latestEvidenceTable.id}`,
    title: latestEvidenceTable.title,
    goal: latestEvidenceTable.description,
    sql: latestEvidenceTable.sql ?? "",
    columns: latestEvidenceTable.columns,
    previewRows: latestEvidenceTable.previewRows as Array<Record<string, string | number>>,
    previewRowCount: latestEvidenceTable.previewRows.length,
    totalRowCount: latestEvidenceTable.totalRowCount ?? latestEvidenceTable.previewRows.length,
    truncated: false,
  };
}

function stripMarkdownTableFromContent(content: string): string {
  const inlineTableIndex = content.indexOf("|");
  if (inlineTableIndex > 0 && content.includes("| ---")) {
    return content.slice(0, inlineTableIndex).trim();
  }

  const lines = content.split("\n");
  const cleanedLines: string[] = [];
  let skippingTable = false;

  for (const line of lines) {
    const trimmed = line.trim();
    const looksLikeTableRow = trimmed.startsWith("|") && trimmed.endsWith("|");
    const looksLikeSeparator = /^(\|\s*:?-{3,}:?\s*)+\|?$/.test(trimmed);

    if (looksLikeTableRow || looksLikeSeparator) {
      skippingTable = true;
      continue;
    }

    if (skippingTable && !trimmed) {
      continue;
    }

    cleanedLines.push(line);
  }

  return cleanedLines.join("\n").trim();
}

export function adaptBackendWorkspacePayload(
  payload: BackendWorkflowWorkspacePayload,
  envelope?: BackendWorkspaceEnvelope
): WorkspaceViewModel {
  const session = buildSession(payload, envelope);
  const sessions = buildSessions(session, envelope);
  const queryResults = adaptQueryResults(payload);
  const evidenceArtifacts = adaptEvidenceArtifacts(payload);
  const insightSummaries = adaptInsightSummaries(payload);
  const currentVersion = payload.data_context?.working_table_version ?? 0;
  const datasetVersions =
    payload.execution?.transformation_history?.map((record) => ({
      version: record.version,
      label: record.action,
      tableName: record.target_table_name,
      changeSummary: record.description,
      current: record.version === currentVersion,
    })) ?? [];

  return {
    session,
    sessions,
    dataset: {
      fileName: payload.input?.uploaded_file_name ?? "local.csv",
      rowCount: payload.data_context?.schema_summary?.row_count ?? 0,
      columnCount: payload.data_context?.schema_summary?.column_count ?? 0,
      sourceTableName: payload.data_context?.source_table_name ?? "source_table",
      workingTableName: payload.data_context?.working_table_name ?? "working_table",
      workingTableVersion: payload.data_context?.working_table_version ?? 0,
      metricColumns: payload.data_context?.dataset_profile?.numeric_columns ?? [],
      dimensionColumns: payload.data_context?.dataset_profile?.categorical_columns ?? [],
      timeColumns: payload.data_context?.dataset_profile?.likely_time_columns ?? [],
    },
    datasetVersions:
      datasetVersions.length > 0
        ? datasetVersions
        : [
            {
              version: currentVersion,
              label: "Current working dataset",
              tableName: payload.data_context?.working_table_name ?? "working_table",
              changeSummary: "Workspace initialized from the current backend session.",
              current: true,
            },
          ],
    activeAgent: payload.runtime?.active_agent ?? "router",
    pendingConfirmation: payload.pending_confirmation?.prompt,
    insightSummaries,
    candidateConclusion: payload.execution?.candidate_conclusion ?? undefined,
    queryResults,
    evidenceArtifacts,
    sqlTrace:
      payload.execution?.sql_query_history?.map((record, index) => ({
        resultId: record.result_id ?? `sql-${index + 1}`,
        goal: record.goal ?? "SQL trace",
        sql: record.sql,
        status: record.status,
        targetTable: record.target_table ?? payload.data_context?.working_table_name ?? "working_table",
        rowCount: record.row_count ?? 0,
        columns: record.columns ?? [],
      })) ?? [],
    transformationHistory:
      payload.execution?.transformation_history?.map((record) => ({
        version: record.version,
        agent: record.agent,
        action: record.action,
        description: record.description,
        sourceTableName: record.source_table_name,
        targetTableName: record.target_table_name,
      })) ?? [],
    handoffHistory:
      payload.runtime?.handoff_history?.map((record) => ({
        fromAgent: record.from_agent,
        toAgent: record.to_agent,
        reason: record.reason,
        turnIndex: record.turn_index,
        evidenceRefs: record.evidence_refs ?? [],
      })) ?? [],
    conversation: adaptConversation(
      payload,
      queryResults,
      evidenceArtifacts,
      insightSummaries,
    ),
  };
}

export function normalizeWorkspacePayload(payload: unknown): WorkspaceViewModel {
  const envelope =
    payload && typeof payload === "object" && "workspace" in payload
      ? (payload as BackendWorkspaceEnvelope)
      : undefined;
  const candidate = envelope?.workspace ?? payload;

  if (isWorkspaceViewModel(candidate)) {
    return candidate;
  }

  return adaptBackendWorkspacePayload(
    candidate as BackendWorkflowWorkspacePayload,
    envelope,
  );
}
