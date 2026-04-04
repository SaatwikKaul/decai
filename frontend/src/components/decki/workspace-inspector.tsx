"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { InspectorTab, SelectedArtifactId, WorkspaceViewModel } from "@/lib/contracts";
import {
  makeArtifactSelectionId,
  resolveInspectorSelection,
} from "@/lib/workspace-selectors";
import { cn } from "@/lib/utils";

interface WorkspaceInspectorProps {
  workspace: WorkspaceViewModel;
  selectedArtifactId: SelectedArtifactId | null;
  onSelectArtifact: (artifactId: SelectedArtifactId) => void;
}

const tabs: Array<{ id: InspectorTab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "evidence", label: "Evidence" },
  { id: "sql", label: "SQL Trace" },
];

function InspectorSection({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <section className="space-y-3">
      <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[color:var(--decki-subtle)]">
        {label}
      </p>
      {children}
    </section>
  );
}

function InspectorTablePreview({
  columns,
  previewRows,
}: {
  columns: string[];
  previewRows: Array<Record<string, string | number | null>>;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-[color:var(--decki-line)] bg-white">
      <Table>
        <TableHeader>
          <TableRow className="border-[color:var(--decki-line)] hover:bg-transparent">
            {columns.map((column) => (
              <TableHead
                key={column}
                className="px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-[color:var(--decki-subtle)]"
              >
                {column}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {previewRows.map((row, rowIndex) => (
            <TableRow
              key={`inspector-row-${rowIndex}`}
              className="border-[color:var(--decki-line)] hover:bg-transparent"
            >
              {columns.map((column) => (
                <TableCell
                  key={`inspector-cell-${rowIndex}-${column}`}
                  className="px-3 py-2 text-[13px] text-[color:var(--decki-muted)]"
                >
                  {String(row[column] ?? "—")}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export function WorkspaceInspector({
  workspace,
  selectedArtifactId,
  onSelectArtifact,
}: WorkspaceInspectorProps) {
  const [tab, setTab] = useState<InspectorTab>("overview");
  const selectedArtifact = resolveInspectorSelection(workspace, selectedArtifactId);

  return (
    <aside className="min-h-screen bg-[#fcfcfd]">
      <div className="px-5 py-6">
        <h2 className="text-[20px] font-semibold text-[color:var(--decki-text)]">
          Inspector
        </h2>
      </div>

      <Separator className="bg-[color:var(--decki-line)]" />

      <div className="px-5 py-4">
        <Tabs value={tab} onValueChange={(value) => setTab(value as InspectorTab)}>
          <TabsList className="h-auto gap-4 rounded-none bg-transparent p-0">
            {tabs.map((item) => (
              <TabsTrigger
                key={item.id}
                value={item.id}
                className="rounded-none border-b-2 border-transparent px-0 py-1 text-sm font-medium text-[color:var(--decki-subtle)] data-[state=active]:border-[color:var(--decki-text)] data-[state=active]:bg-transparent data-[state=active]:text-[color:var(--decki-text)] data-[state=active]:shadow-none"
              >
                {item.label}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value="overview" className="mt-6 space-y-8">
            <InspectorSection label="Active Agent">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#8b5cf6]" />
                  <p className="text-sm font-semibold text-[color:var(--decki-text)]">
                    {workspace.activeAgent} agent
                  </p>
                </div>
                <p className="text-sm text-[color:var(--decki-muted)]">
                  Ownership persists across turns.
                </p>
              </div>
            </InspectorSection>

            <InspectorSection label="Insights">
              <ul className="space-y-3 text-sm leading-7 text-[color:var(--decki-muted)]">
                {workspace.insightSummaries.map((insight) => (
                  <li key={insight} className="flex gap-3">
                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[color:var(--decki-line-strong)]" />
                    <span>{insight}</span>
                  </li>
                ))}
              </ul>
            </InspectorSection>

            <InspectorSection label="Working Table">
              <div className="space-y-3 text-sm text-[color:var(--decki-muted)]">
                <div className="flex justify-between gap-3">
                  <span>Source</span>
                  <span className="font-mono text-[11px] text-[color:var(--decki-subtle)]">
                    {workspace.dataset.sourceTableName}
                  </span>
                </div>
                <div className="flex justify-between gap-3">
                  <span>Working</span>
                  <span className="font-mono text-[11px] text-[color:var(--decki-subtle)]">
                    {workspace.dataset.workingTableName}
                  </span>
                </div>
                <div className="flex justify-between gap-3">
                  <span>Rows</span>
                  <span>{workspace.dataset.rowCount.toLocaleString()}</span>
                </div>
                <div className="flex justify-between gap-3">
                  <span>Cols</span>
                  <span>{workspace.dataset.columnCount}</span>
                </div>
              </div>
            </InspectorSection>

            <InspectorSection label="Selected Artifact">
              {selectedArtifact ? (
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Badge
                      variant="outline"
                      className="rounded-md border-[color:var(--decki-line)] bg-white px-1.5 py-0 text-[10px] font-medium text-[color:var(--decki-subtle)]"
                    >
                      {selectedArtifact.label}
                    </Badge>
                    <p className="text-sm font-semibold text-[color:var(--decki-text)]">
                      {selectedArtifact.title}
                    </p>
                  </div>
                  <p className="text-sm leading-6 text-[color:var(--decki-muted)]">
                    {selectedArtifact.description}
                  </p>
                  {selectedArtifact.sql ? (
                    <pre className="overflow-x-auto rounded-xl border border-[color:var(--decki-line)] bg-white p-3 font-mono text-[11px] leading-6 text-[color:var(--decki-muted)]">
                      <code>{selectedArtifact.sql}</code>
                    </pre>
                  ) : null}
                  {selectedArtifact.columns?.length && selectedArtifact.previewRows?.length ? (
                    <div className="space-y-2">
                      <p className="text-xs font-medium text-[color:var(--decki-subtle)]">
                        Preview rows
                        {selectedArtifact.totalRowCount
                          ? ` · ${selectedArtifact.totalRowCount.toLocaleString()} total`
                          : ""}
                      </p>
                      <InspectorTablePreview
                        columns={selectedArtifact.columns}
                        previewRows={selectedArtifact.previewRows}
                      />
                    </div>
                  ) : null}
                </div>
              ) : (
                <p className="text-sm text-[color:var(--decki-muted)]">
                  No artifact selected.
                </p>
              )}
            </InspectorSection>
          </TabsContent>

          <TabsContent value="evidence" className="mt-6">
            <InspectorSection label="Evidence">
              <div className="space-y-3">
                {workspace.evidenceArtifacts.map((artifact) => (
                  <div key={artifact.id} className="space-y-3">
                    <button
                      type="button"
                      onClick={() => onSelectArtifact(makeArtifactSelectionId(artifact.id))}
                      className={cn(
                        "block w-full space-y-1 border-l pl-3 text-left transition-colors",
                        selectedArtifactId === makeArtifactSelectionId(artifact.id)
                          ? "border-[color:var(--decki-accent)]"
                          : "border-[color:var(--decki-line)]"
                      )}
                    >
                      <p className="text-sm font-semibold text-[color:var(--decki-text)]">
                        {artifact.title}
                      </p>
                      <p className="text-sm text-[color:var(--decki-muted)]">
                        {artifact.description}
                      </p>
                    </button>
                    {selectedArtifactId === makeArtifactSelectionId(artifact.id) &&
                    selectedArtifact?.id === makeArtifactSelectionId(artifact.id) &&
                    selectedArtifact.columns?.length &&
                    selectedArtifact.previewRows?.length ? (
                      <InspectorTablePreview
                        columns={selectedArtifact.columns}
                        previewRows={selectedArtifact.previewRows}
                      />
                    ) : null}
                  </div>
                ))}
              </div>
            </InspectorSection>
          </TabsContent>

          <TabsContent value="sql" className="mt-6">
            <InspectorSection label="SQL Trace">
              <div className="space-y-4">
                {workspace.sqlTrace.map((record) => (
                  <div key={record.resultId} className="space-y-2">
                    <p className="text-sm font-semibold text-[color:var(--decki-text)]">
                      {record.goal}
                    </p>
                    <pre className="overflow-x-auto rounded-xl border border-[color:var(--decki-line)] bg-white p-3 font-mono text-[11px] leading-6 text-[color:var(--decki-muted)]">
                      <code>{record.sql}</code>
                    </pre>
                  </div>
                ))}
              </div>
            </InspectorSection>
          </TabsContent>
        </Tabs>
      </div>
    </aside>
  );
}
