import {
  InspectorSelection,
  SelectedArtifactId,
  WorkspaceViewModel,
} from "@/lib/contracts";

export function makeArtifactSelectionId(artifactId: string): SelectedArtifactId {
  return `artifact:${artifactId}`;
}

export function makeTableSelectionId(resultId: string): SelectedArtifactId {
  return `table:${resultId}`;
}

export function getDefaultSelectedArtifactId(
  workspace: WorkspaceViewModel
): SelectedArtifactId | null {
  if (workspace.evidenceArtifacts[0]) {
    return makeArtifactSelectionId(workspace.evidenceArtifacts[0].id);
  }

  if (workspace.queryResults[0]) {
    return makeTableSelectionId(workspace.queryResults[0].resultId);
  }

  return null;
}

export function resolveInspectorSelection(
  workspace: WorkspaceViewModel,
  selectedArtifactId: SelectedArtifactId | null
): InspectorSelection | null {
  if (!selectedArtifactId) {
    return null;
  }

  if (selectedArtifactId.startsWith("artifact:")) {
    const artifactId = selectedArtifactId.replace("artifact:", "");
    const artifact = workspace.evidenceArtifacts.find((item) => item.id === artifactId);

    if (!artifact) {
      return null;
    }

    const linkedResult = artifact.sourceResultId
      ? workspace.queryResults.find((item) => item.resultId === artifact.sourceResultId)
      : undefined;

    return {
      id: selectedArtifactId,
      type: "artifact",
      title: artifact.title,
      label:
        artifact.kind === "evidence_table"
          ? "Evidence"
          : artifact.kind === "chart_payload"
            ? "Chart payload"
            : "Finding",
      description: artifact.description,
      stat: artifact.stat,
      sourceResultId: artifact.sourceResultId,
      sql: linkedResult?.sql ?? artifact.sql,
      columns: linkedResult?.columns ?? artifact.columns,
      previewRows: linkedResult?.previewRows ?? artifact.previewRows,
      totalRowCount: linkedResult?.totalRowCount ?? artifact.totalRowCount,
    };
  }

  const resultId = selectedArtifactId.replace("table:", "");
  const table = workspace.queryResults.find((item) => item.resultId === resultId);

  if (!table) {
    return null;
  }

  return {
    id: selectedArtifactId,
    type: "table",
    title: table.title,
    label: "Table",
    description: table.goal,
    sql: table.sql,
    columns: table.columns,
    previewRows: table.previewRows,
    totalRowCount: table.totalRowCount,
  };
}
