"use client";

import { EvidenceArtifact } from "@/lib/contracts";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface ArtifactCardProps {
  artifact: EvidenceArtifact;
  selected?: boolean;
  onSelect?: () => void;
}

export function ArtifactCard({ artifact, selected, onSelect }: ArtifactCardProps) {
  const kindLabel =
    artifact.kind === "evidence_table"
      ? "Evidence"
      : artifact.kind === "chart_payload"
        ? "Table"
        : "Finding";

  return (
    <button
      type="button"
      onClick={onSelect}
      className="block w-full space-y-1.5 text-left"
    >
      <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-[color:var(--decki-subtle)]">
        <span>{kindLabel}</span>
        {artifact.stat ? (
          <Badge
            variant="outline"
            className="rounded-md border-[color:var(--decki-line)] bg-transparent px-1.5 py-0 text-[10px] font-medium text-[color:var(--decki-accent-strong)]"
          >
            {artifact.stat}
          </Badge>
        ) : null}
      </div>
      <div
        className={cn(
          "border-l pl-4 transition-colors",
          selected
            ? "border-[color:var(--decki-accent)]"
            : "border-[color:var(--decki-line)]"
        )}
      >
        <p className="text-[14px] font-semibold text-[color:var(--decki-text)]">
          {artifact.title}
        </p>
        <p className="mt-1 text-sm leading-6 text-[color:var(--decki-muted)]">
          {artifact.description}
        </p>
      </div>
    </button>
  );
}
