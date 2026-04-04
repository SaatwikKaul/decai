"use client";

import { FormEvent, useState } from "react";
import { ChatMessageBlock } from "@/components/decki/chat-message-block";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { SelectedArtifactId, WorkspaceViewModel } from "@/lib/contracts";

interface ChatWorkspaceProps {
  workspace: WorkspaceViewModel;
  selectedArtifactId: SelectedArtifactId | null;
  isBusy?: boolean;
  error?: string | null;
  onSelectArtifact: (artifactId: SelectedArtifactId) => void;
  onSendMessage: (content: string) => Promise<void>;
}

function ThesisStrip({ workspace }: Pick<ChatWorkspaceProps, "workspace">) {
  const thesis = workspace.candidateConclusion ?? "The workspace is ready for the next analytical turn.";
  const highlights =
    workspace.insightSummaries.length > 0
      ? workspace.insightSummaries.slice(0, 3)
      : ["Send a message to build the first grounded findings from the current workspace."];

  return (
    <div className="border-b border-[color:var(--decki-line)] bg-[#fffdf6] px-8 py-3">
      <div className="flex items-start gap-3">
        <div className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-[#f4b740]" />
        <div className="min-w-0">
          <p className="text-sm font-medium text-[color:var(--decki-text)]">
            Current thesis: {thesis}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {highlights.map((insight) => (
              <Badge
                key={insight}
                variant="outline"
                className="rounded-md border-[color:var(--decki-line)] bg-white px-2 py-1 text-[11px] font-normal text-[color:var(--decki-muted)]"
              >
                {insight}
              </Badge>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export function ChatWorkspace({
  workspace,
  selectedArtifactId,
  isBusy,
  error,
  onSelectArtifact,
  onSendMessage,
}: ChatWorkspaceProps) {
  const [draft, setDraft] = useState(
    "Why did margin pressure concentrate in Technology instead of spreading evenly across categories?"
  );
  const hasDataset = workspace.dataset.rowCount > 0;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!draft.trim() || isBusy || !hasDataset) {
      return;
    }

    const currentDraft = draft;
    setDraft("");
    await onSendMessage(currentDraft);
  }

  return (
    <main className="flex min-h-screen flex-col border-r border-[color:var(--decki-line)] bg-white">
      <header className="px-8 py-6">
        <div className="flex items-center gap-3">
          <h1 className="text-[19px] font-semibold text-[color:var(--decki-text)]">
            {workspace.session.title}
          </h1>
          <Badge
            variant="outline"
            className="rounded-md border-[color:var(--decki-line)] bg-[color:var(--decki-panel-2)] px-2 py-0.5 text-[11px] font-medium text-[color:var(--decki-subtle)]"
          >
            {workspace.activeAgent}
          </Badge>
          <Badge
            variant="outline"
            className="rounded-md border-[color:var(--decki-line)] bg-[color:var(--decki-panel-2)] px-2 py-0.5 text-[11px] font-medium text-[color:var(--decki-subtle)]"
          >
            v{workspace.dataset.workingTableVersion}
          </Badge>
        </div>
      </header>

      <ThesisStrip workspace={workspace} />

      <div className="flex-1 overflow-hidden">
        <ScrollArea className="h-[calc(100vh-210px)]">
          <div className="mx-auto max-w-4xl px-8 py-8">
            {workspace.conversation.length ? (
              <div className="space-y-9">
                {workspace.conversation.map((message) => (
                  <ChatMessageBlock
                    key={message.id}
                    message={message}
                    selectedArtifactId={selectedArtifactId}
                    onSelectArtifact={onSelectArtifact}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-3xl border border-[color:var(--decki-line)] bg-[color:var(--decki-panel-2)] px-6 py-8 text-sm text-[color:var(--decki-muted)]">
                Upload a CSV from the left rail to create a workspace, then continue the analysis here.
              </div>
            )}
          </div>
        </ScrollArea>
      </div>

      <div className="border-t border-[color:var(--decki-line)] bg-white px-8 py-4">
        {error ? (
          <div className="mx-auto mb-3 max-w-4xl text-sm text-[#b42318]">{error}</div>
        ) : null}
        <form className="mx-auto flex max-w-4xl items-end gap-3" onSubmit={handleSubmit}>
          <Textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            disabled={isBusy || !hasDataset}
            placeholder={
              hasDataset
                ? undefined
                : "Upload a CSV to initialize the workspace before sending messages."
            }
            className="min-h-0 resize-none rounded-2xl border-[color:var(--decki-line)] bg-[color:var(--decki-panel-2)] px-4 py-3 text-sm leading-6 text-[color:var(--decki-text)] shadow-none"
          />
          <Button
            type="submit"
            size="icon"
            disabled={isBusy || !draft.trim() || !hasDataset}
            className="mb-1 h-9 w-9 rounded-xl bg-[color:var(--decki-accent)] text-white hover:bg-[color:var(--decki-accent-strong)]"
          >
            ↗
          </Button>
        </form>
      </div>
    </main>
  );
}
