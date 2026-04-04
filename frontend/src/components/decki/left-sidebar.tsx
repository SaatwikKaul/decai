"use client";

import { ChangeEvent, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { SessionSummary, WorkspaceViewModel } from "@/lib/contracts";
import { cn } from "@/lib/utils";

interface LeftSidebarProps {
  workspace: WorkspaceViewModel;
  isBusy?: boolean;
  onSelectSession: (sessionId: string) => void;
  onCreateSession: (file: File) => Promise<void>;
}

function SessionItem({
  session,
  active,
  onSelect,
}: {
  session: SessionSummary;
  active?: boolean;
  onSelect: (sessionId: string) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onSelect(session.id)}
      className={cn(
        "w-full rounded-xl px-3 py-3 text-left transition-colors",
        active
          ? "bg-white/8 text-[color:var(--decki-rail-text)]"
          : "text-[color:var(--decki-rail-muted)] hover:bg-white/6 hover:text-white"
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{session.title}</p>
          <p className="mt-1 text-[11px] opacity-75">{session.lastUpdated}</p>
        </div>
        {session.unread ? (
          <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-[color:var(--decki-accent)]" />
        ) : null}
      </div>
    </button>
  );
}

export function LeftSidebar({
  workspace,
  isBusy,
  onSelectSession,
  onCreateSession,
}: LeftSidebarProps) {
  const [selectedFileName, setSelectedFileName] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      setSelectedFileName(null);
      return;
    }

    setSelectedFileName(file.name);
    await onCreateSession(file);
    event.target.value = "";
    setSelectedFileName(null);
  }

  return (
    <aside className="flex h-full flex-col border-r border-[color:var(--decki-rail-line)] bg-[color:var(--decki-rail)] text-[color:var(--decki-rail-text)]">
      <div className="px-4 py-5">
        <div className="flex items-center gap-2">
          <div className="h-3 w-3 rounded-[3px] bg-[color:var(--decki-accent)]" />
          <p className="text-sm font-semibold uppercase tracking-[0.18em]">Decki</p>
        </div>
        <div className="mt-4 space-y-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={handleFileChange}
          />
          <Button
            type="button"
            disabled={isBusy}
            className="w-full justify-start rounded-xl bg-white/10 text-[color:var(--decki-rail-text)] hover:bg-white/15"
            onClick={() => fileInputRef.current?.click()}
          >
            Upload CSV
          </Button>
          <p className="min-h-4 text-[11px] text-[color:var(--decki-rail-muted)]">
            {selectedFileName ?? "Create a new workspace from a local CSV."}
          </p>
        </div>
      </div>

      <div className="flex-1 px-2">
        <div className="space-y-1">
          {workspace.sessions.map((session) => (
            <SessionItem
              key={session.id}
              session={session}
              active={session.id === workspace.session.id}
              onSelect={onSelectSession}
            />
          ))}
          {!workspace.sessions.length ? (
            <p className="px-3 py-3 text-xs text-[color:var(--decki-rail-muted)]">
              No sessions yet. Upload a CSV to initialize the first analytical workspace.
            </p>
          ) : null}
        </div>
      </div>

      <div className="mt-auto border-t border-[color:var(--decki-rail-line)] px-4 py-4 text-[11px] text-[color:var(--decki-rail-muted)]">
        <p className="truncate">{workspace.dataset.fileName}</p>
        <p className="mt-1 truncate">
          v{workspace.dataset.workingTableVersion} · {workspace.dataset.rowCount.toLocaleString()} rows
        </p>
      </div>
    </aside>
  );
}
