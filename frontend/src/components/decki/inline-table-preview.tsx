"use client";

import { QueryResultArtifact } from "@/lib/contracts";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";

interface InlineTablePreviewProps {
  table: QueryResultArtifact;
  selected?: boolean;
  onSelect?: () => void;
}

export function InlineTablePreview({
  table,
  selected,
  onSelect,
}: InlineTablePreviewProps) {
  return (
    <button type="button" onClick={onSelect} className="block w-full space-y-2 text-left">
      <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-[color:var(--decki-subtle)]">
        <span>Table</span>
        <span className="normal-case text-[13px] font-semibold tracking-normal text-[color:var(--decki-text)]">
          {table.title}
        </span>
      </div>
      <div
        className={cn(
          "overflow-hidden border-t bg-white",
          selected
            ? "border-[color:var(--decki-accent)]"
            : "border-[color:var(--decki-line)]"
        )}
      >
        <Table>
          <TableHeader>
            <TableRow className="border-[color:var(--decki-line)] hover:bg-transparent">
              {table.columns.map((column) => (
                <TableHead
                  key={column}
                  className="px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-[color:var(--decki-subtle)]"
                >
                  {column}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {table.previewRows.map((row, rowIndex) => (
              <TableRow
                key={`${table.resultId}-${rowIndex}`}
                className="border-[color:var(--decki-line)] hover:bg-transparent"
              >
                {table.columns.map((column) => (
                  <TableCell
                    key={`${table.resultId}-${rowIndex}-${column}`}
                    className="px-4 py-2.5 text-[13px] text-[color:var(--decki-muted)]"
                  >
                    {String(row[column] ?? "—")}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </button>
  );
}
