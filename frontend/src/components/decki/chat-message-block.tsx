"use client";

import { ChatMessage } from "@/lib/contracts";
import { ArtifactCard } from "@/components/decki/artifact-card";
import { InlineTablePreview } from "@/components/decki/inline-table-preview";
import { cn } from "@/lib/utils";
import { SelectedArtifactId } from "@/lib/contracts";
import {
  makeArtifactSelectionId,
  makeTableSelectionId,
} from "@/lib/workspace-selectors";

interface ChatMessageBlockProps {
  message: ChatMessage;
  selectedArtifactId: SelectedArtifactId | null;
  onSelectArtifact: (artifactId: SelectedArtifactId) => void;
}

export function ChatMessageBlock({
  message,
  selectedArtifactId,
  onSelectArtifact,
}: ChatMessageBlockProps) {
  const isAssistant = message.role === "assistant";
  const agentHue =
    message.agent === "router"
      ? "#f4b740"
      : message.agent === "data_prep"
        ? "#3ba4f6"
        : "#8b5cf6";

  return (
    <article className="space-y-3">
      <div className={cn("flex gap-3", isAssistant ? "items-start" : "justify-end")}>
        {isAssistant ? (
          <span
            className="mt-2 h-2.5 w-2.5 shrink-0 rounded-full"
            style={{ backgroundColor: agentHue }}
          />
        ) : null}

        <div className={cn("min-w-0", isAssistant ? "max-w-4xl flex-1" : "max-w-2xl")}>
          <div className="mb-2 flex items-center gap-2">
            <p className="text-sm font-semibold text-[color:var(--decki-text)]">
              {message.agent ? `${message.agent.replace("_", " ")} agent` : "You"}
            </p>
            <p className="text-xs text-[color:var(--decki-subtle)]">{message.createdAt}</p>
          </div>

          <div
            className={cn(
              isAssistant
                ? "space-y-4"
                : "rounded-2xl bg-[color:var(--decki-panel-user)] px-4 py-4"
            )}
          >
            <p className="text-[15px] leading-8 text-[color:var(--decki-text)]">
              {message.content}
            </p>

            {(message.tables?.length || message.artifacts?.length || message.insights?.length) ? (
              <div className="ml-3 border-l border-[color:var(--decki-line)] pl-4">
                <div className="space-y-4">
                  {message.insights?.length ? (
                    <div className="space-y-2">
                      {message.insights.map((insight) => (
                        <div
                          key={insight}
                          className="text-sm leading-6 text-[color:var(--decki-muted)]"
                        >
                          {insight}
                        </div>
                      ))}
                    </div>
                  ) : null}

                  {message.tables?.length ? (
                    <div className="space-y-3">
                      {message.tables.map((table) => (
                        <InlineTablePreview
                          key={table.resultId}
                          table={table}
                          selected={selectedArtifactId === makeTableSelectionId(table.resultId)}
                          onSelect={() => onSelectArtifact(makeTableSelectionId(table.resultId))}
                        />
                      ))}
                    </div>
                  ) : null}

                  {message.artifacts?.length ? (
                    <div className="space-y-3">
                      {message.artifacts.map((artifact) => (
                        <ArtifactCard
                          key={artifact.id}
                          artifact={artifact}
                          selected={selectedArtifactId === makeArtifactSelectionId(artifact.id)}
                          onSelect={() => onSelectArtifact(makeArtifactSelectionId(artifact.id))}
                        />
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </article>
  );
}
