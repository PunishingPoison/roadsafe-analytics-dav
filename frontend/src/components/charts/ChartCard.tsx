"use client";

import React from "react";
import { Badge, Card } from "@/components/ui/primitives";

interface ChartCardProps {
  title: string;
  subtitle?: string;
  grain?: string;
  interpretation?: string;
  rightSlot?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export function ChartCard({
  title,
  subtitle,
  grain,
  interpretation,
  rightSlot,
  children,
  className,
}: ChartCardProps) {
  return (
    <Card className={`p-5 flex flex-col gap-3 ${className || ""}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-[var(--ink-primary)] leading-snug">
            {title}
          </h3>
          {subtitle && (
            <p className="text-xs text-[var(--ink-muted)] mt-0.5">{subtitle}</p>
          )}
        </div>
        <div className="flex items-center gap-2">
          {grain && <Badge tone="accent">{grain}</Badge>}
          {rightSlot}
        </div>
      </div>

      <div className="w-full">{children}</div>

      {interpretation && (
        <div className="rounded-md bg-[var(--bg-subtle)] px-3 py-2 text-xs text-[var(--ink-secondary)] leading-relaxed border border-[var(--border-hairline)]">
          <span className="font-semibold text-[var(--ink-primary)]">Interpretation: </span>
          {interpretation}
        </div>
      )}
    </Card>
  );
}
