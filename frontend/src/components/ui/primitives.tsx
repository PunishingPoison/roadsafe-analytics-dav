"use client";

import React from "react";
import { clsx } from "clsx";

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={clsx(
        "rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-surface)]",
        className
      )}
    >
      {children}
    </div>
  );
}

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: "neutral" | "fatal" | "serious" | "slight" | "accent" | "success";
  className?: string;
}) {
  const tones = {
    neutral:
      "bg-[var(--bg-subtle)] text-[var(--ink-secondary)] border-[var(--border-hairline)]",
    fatal: "bg-red-50 text-red-700 border-red-200 dark:bg-red-950/50 dark:text-red-300 dark:border-red-900",
    serious:
      "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-900",
    slight:
      "bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/50 dark:text-sky-300 dark:border-sky-900",
    accent:
      "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/50 dark:text-blue-300 dark:border-blue-900",
    success:
      "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-900",
  };
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium",
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function KpiCard({
  label,
  value,
  subtext,
  tone = "neutral",
}: {
  label: string;
  value: string;
  subtext?: string;
  tone?: "neutral" | "fatal" | "serious" | "slight" | "accent";
}) {
  const barColors = {
    neutral: "bg-[var(--ink-muted)]",
    fatal: "bg-[#DC2626]",
    serious: "bg-[#D97706]",
    slight: "bg-[#0284C7]",
    accent: "bg-[#1D4ED8]",
  };
  return (
    <Card className="p-4 flex flex-col justify-between gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[var(--ink-secondary)]">
          {label}
        </span>
        <span className={clsx("h-2 w-2 rounded-full", barColors[tone])} />
      </div>
      <div className="text-2xl font-semibold tracking-tight tabular-nums text-[var(--ink-primary)]">
        {value}
      </div>
      {subtext && (
        <div className="text-xs text-[var(--ink-muted)] leading-snug">
          {subtext}
        </div>
      )}
    </Card>
  );
}

export function LoadingPanel({ message = "Querying DuckDB analytics..." }: { message?: string }) {
  return (
    <Card className="p-8 flex items-center justify-center text-sm text-[var(--ink-muted)]">
      <div className="flex items-center gap-3">
        <div className="h-4 w-4 animate-spin rounded-full border-2 border-[var(--accent-primary)] border-t-transparent" />
        <span>{message}</span>
      </div>
    </Card>
  );
}

export function ErrorPanel({
  error,
  onRetry,
}: {
  error: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="p-6 border-red-200 bg-red-50/50 dark:bg-red-950/20 dark:border-red-900">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="text-sm font-semibold text-red-700 dark:text-red-300">
            Unable to load analytical data
          </h3>
          <p className="text-xs text-red-600 dark:text-red-400 mt-1">{error}</p>
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="rounded-md border border-red-300 bg-white px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
          >
            Retry query
          </button>
        )}
      </div>
    </Card>
  );
}
