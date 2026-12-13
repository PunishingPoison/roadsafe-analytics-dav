"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Layers } from "lucide-react";
import { apiGet } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { Badge, Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";
import type { PipelineReport } from "@/types/analytics";

export default function PreprocessingPage() {
  const [report, setReport] = useState<PipelineReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dictFilter, setDictFilter] = useState("");

  useEffect(() => {
    apiGet<PipelineReport>("/api/data/quality")
      .then(setReport)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load report"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingPanel message="Loading preprocessing & cleaning report..." />;
  if (error || !report) return <ErrorPanel error={error || "Report unavailable."} />;

  const tables = ["collisions", "casualties", "vehicles"] as const;
  const filteredDict = report.data_dictionary.filter(
    (d) =>
      !dictFilter.trim() ||
      d.column.toLowerCase().includes(dictFilter.toLowerCase()) ||
      d.description.toLowerCase().includes(dictFilter.toLowerCase()) ||
      d.table.toLowerCase().includes(dictFilter.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <Card className="p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1 max-w-3xl">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-[var(--accent-primary)]" />
            <h2 className="text-sm font-semibold">
              Data Cleaning, Transformation & Feature Engineering Impact
            </h2>
          </div>
          <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
            Stage 02 transforms raw STATS19 exports into typed Parquet and DuckDB tables while preserving genuine collision rows. Numeric{" "}
            <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">-1</code> sentinels and corrupted vehicle ages (e.g., 26 entries coded as 2023) are converted to{" "}
            <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">*_clean</code> nulls so statistics remain unbiased without dropping valid crashes.
          </p>
        </div>
        <Link
          href="/overview"
          className="inline-flex items-center gap-1 rounded-md bg-[var(--accent-primary)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 shrink-0"
        >
          <span>Next: Executive Overview</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </Card>

      {/* Before vs After Cleaning Table */}
      <Card className="p-5 space-y-3">
        <h3 className="text-sm font-semibold">Before vs. After Cleaning Summary</h3>
        <div className="overflow-x-auto border border-[var(--border-hairline)] rounded-md">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)]">
              <tr>
                <th className="px-3 py-2 font-semibold">Dataset Table</th>
                <th className="px-3 py-2 font-semibold text-right">Raw Rows</th>
                <th className="px-3 py-2 font-semibold text-right">Raw Cols</th>
                <th className="px-3 py-2 font-semibold text-right">Cleaned Rows</th>
                <th className="px-3 py-2 font-semibold text-right">Cleaned + Derived Cols</th>
                <th className="px-3 py-2 font-semibold text-right">Row Retention</th>
                <th className="px-3 py-2 font-semibold">Grain & Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {tables.map((t) => {
                const raw = report.raw_profiles[t];
                const clean = report.clean_profiles[t];
                const pct = raw.row_count ? ((clean.row_count / raw.row_count) * 100).toFixed(2) : "100.00";
                return (
                  <tr key={t}>
                    <td className="px-3 py-2 font-semibold capitalize">{t}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{formatNumber(raw.row_count)}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{raw.column_count}</td>
                    <td className="px-3 py-2 text-right tabular-nums font-semibold">{formatNumber(clean.row_count)}</td>
                    <td className="px-3 py-2 text-right tabular-nums text-[var(--accent-primary)] font-semibold">
                      {clean.column_count} (+{clean.column_count - raw.column_count})
                    </td>
                    <td className="px-3 py-2 text-right tabular-nums">{pct}%</td>
                    <td className="px-3 py-2">
                      <Badge tone="success">
                        <CheckCircle2 className="h-3 w-3" /> Preserved & Enriched
                      </Badge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Cleaning Steps Log */}
      <Card className="p-5 space-y-3">
        <h3 className="text-sm font-semibold">Documented Transformation & Cleaning Pipeline</h3>
        <div className="space-y-2.5">
          {report.cleaning_steps.map((s) => (
            <div
              key={s.step}
              className="rounded-md border border-[var(--border-hairline)] p-3.5 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold text-[var(--ink-primary)]">{s.step}</span>
                  <Badge tone="neutral">{s.target}</Badge>
                </div>
                <p className="text-xs text-[var(--ink-secondary)]">{s.rule}</p>
                <p className="text-[11px] text-[var(--ink-muted)]">
                  <span className="font-medium text-[var(--ink-secondary)]">Rationale:</span> {s.rationale}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <div className="text-[10px] text-[var(--ink-muted)]">Records Evaluated / Adjusted</div>
                <div className="text-sm font-semibold tabular-nums text-[var(--accent-primary)]">
                  {formatNumber(s.rows_affected)}
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Data Dictionary */}
      <Card className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold">Processed Schema & Feature Engineering Dictionary</h3>
            <p className="text-xs text-[var(--ink-muted)]">
              Key source, cleaned, and derived fields stored in DuckDB and Parquet.
            </p>
          </div>
          <input
            type="search"
            value={dictFilter}
            onChange={(e) => setDictFilter(e.target.value)}
            placeholder="Filter column or table..."
            className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs w-64"
          />
        </div>
        <div className="overflow-x-auto max-h-96 border border-[var(--border-hairline)] rounded-md">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)] sticky top-0">
              <tr>
                <th className="px-3 py-2 font-semibold">Table</th>
                <th className="px-3 py-2 font-semibold">Column</th>
                <th className="px-3 py-2 font-semibold">Type</th>
                <th className="px-3 py-2 font-semibold">Role</th>
                <th className="px-3 py-2 font-semibold">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {filteredDict.map((row, idx) => (
                <tr key={`${row.table}-${row.column}-${idx}`}>
                  <td className="px-3 py-2 font-medium">{row.table}</td>
                  <td className="px-3 py-2 font-mono text-[11px]">{row.column}</td>
                  <td className="px-3 py-2 text-[var(--ink-muted)]">{row.type}</td>
                  <td className="px-3 py-2">
                    <Badge tone={row.role.includes("Derived") ? "accent" : "neutral"}>{row.role}</Badge>
                  </td>
                  <td className="px-3 py-2 text-[var(--ink-secondary)]">{row.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
