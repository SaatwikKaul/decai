"use client";

import { ChatWorkspace } from "@/components/decki/chat-workspace";
import { LeftSidebar } from "@/components/decki/left-sidebar";
import { WorkspaceInspector } from "@/components/decki/workspace-inspector";
import { SelectedArtifactId, WorkspaceViewModel } from "@/lib/contracts";

interface AppShellProps {
  workspace: WorkspaceViewModel;
  selectedArtifactId: SelectedArtifactId | null;
  isBusy?: boolean;
  error?: string | null;
  onSelectArtifact: (artifactId: SelectedArtifactId) => void;
  onSelectSession: (sessionId: string) => void;
  onCreateSession: (file: File) => Promise<void>;
  onSendMessage: (content: string) => Promise<void>;
}

export function AppShell({
  workspace,
  selectedArtifactId,
  isBusy,
  error,
  onSelectArtifact,
  onSelectSession,
  onCreateSession,
  onSendMessage,
}: AppShellProps) {
  return (
    <div className="min-h-screen bg-[color:var(--decki-bg)] text-[color:var(--decki-text)]">
      <div className="mx-auto min-h-screen max-w-[1800px] bg-white">
        <div className="grid min-h-screen xl:grid-cols-[180px_minmax(0,1fr)_260px]">
          <LeftSidebar
            workspace={workspace}
            isBusy={isBusy}
            onSelectSession={onSelectSession}
            onCreateSession={onCreateSession}
          />
          <ChatWorkspace
            workspace={workspace}
            error={error}
            isBusy={isBusy}
            selectedArtifactId={selectedArtifactId}
            onSelectArtifact={onSelectArtifact}
            onSendMessage={onSendMessage}
          />
          <WorkspaceInspector
            workspace={workspace}
            selectedArtifactId={selectedArtifactId}
            onSelectArtifact={onSelectArtifact}
          />
        </div>
      </div>
    </div>
  );
}
