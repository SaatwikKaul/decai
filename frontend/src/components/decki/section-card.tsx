import { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface SectionCardProps {
  title: string;
  eyebrow?: string;
  meta?: string;
  children: ReactNode;
  className?: string;
  contentClassName?: string;
}

export function SectionCard({
  title,
  eyebrow,
  meta,
  children,
  className,
  contentClassName,
}: SectionCardProps) {
  return (
    <Card
      className={cn(
        "rounded-[24px] border-[color:var(--decki-line)] bg-[color:var(--decki-panel)]/92 py-0 shadow-[0_18px_60px_rgba(10,14,18,0.18)] backdrop-blur",
        className
      )}
    >
      <CardHeader className="flex flex-row items-start justify-between gap-3 px-4 py-4">
        <div className="space-y-1">
          {eyebrow ? (
            <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[color:var(--decki-subtle)]">
              {eyebrow}
            </p>
          ) : null}
          <CardTitle className="text-sm font-semibold text-[color:var(--decki-text)]">
            {title}
          </CardTitle>
        </div>
        {meta ? (
          <Badge
            variant="outline"
            className="rounded-full border-[color:var(--decki-line)] bg-transparent px-2.5 py-1 text-[11px] font-medium text-[color:var(--decki-subtle)]"
          >
            {meta}
          </Badge>
        ) : null}
      </CardHeader>
      <CardContent className={cn("px-4 pb-4", contentClassName)}>
        {children}
      </CardContent>
    </Card>
  );
}
