"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Database, Play, RefreshCw } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Badge, Card, ErrorPanel, KpiCard, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";
import type { PipelineReport } from "@/types/analytics";

export default function DataQualityPage() {
  const { status, refreshStatus } = useAnalytics();
  const [report, setReport] = useState<PipelineReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTable, setActiveTable] = useState<"collisions" | "casualties" | "vehicles">("collisions");

  const loadReport = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiGet<PipelineReport>("/api/data/quality");
      setReport(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load data quality report.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleRunPipeline = async () => {
    setProcessing(true);
    setError(null);
    try {
      await apiPost("/api/data/process");
      await refreshStatus();
      await loadReport();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ingestion pipeline failed.");
    } finally {
      setProcessing(false);
    }
  };

  const activeProfile = report?.raw_profiles?.[activeTable];
  const topMissingCols = (activeProfile?.columns || [])
    .filter((c) => c.effective_missing_count > 0)
    .sort((a, b) => b.effective_missing_pct - a.effective_missing_pct)
    .slice(0, 12);

  return (
    <div className="space-y-6">
      {/* Stage Intro + Action Bar */}
      <Card className="p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1 max-w-3xl">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-[var(--accent-primary)]" />
            <h2 className="text-sm font-semibold">
              UK Department for Transport STATS19 Source Ingestion & Quality Audit
            </h2>
          </div>
          <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
            Stage 01 verifies the three official five-year CSV files, inspects column schemas, counts both SQL nulls and STATS19{" "}
            <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">-1</code> sentinel codes, checks coordinate bounds for Great Britain, and validates{" "}
            <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">collision_index</code> relational integrity.
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={handleRunPipeline}
            disabled={processing}
            className="inline-flex items-center gap-1.5 rounded-md bg-[var(--accent-primary)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
          >
            {processing ? (
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Play className="h-3.5 w-3.5" />
            )}
            <span>{processing ? "Processing CSVs..." : "Re-run Ingestion Pipeline"}</span>
          </button>
          <Link
            href="/preprocessing"
            className="inline-flex items-center gap-1 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-2 text-xs font-medium text-[var(--ink-primary)] hover:bg-[var(--bg-subtle)]"
          >
            <span>Next: Preprocessing</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </Card>

      {/* Source File Inventory */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(status?.datasets || []).map((ds) => (
          <Card key={ds.key} className="p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold capitalize">{ds.key} CSV</span>
              <Badge tone={ds.found ? "success" : "fatal"}>
                {ds.found ? "Detected" : "Missing"}
              </Badge>
            </div>
            <div className="text-[11px] font-mono text-[var(--ink-muted)] truncate" title={ds.filename}>
              {ds.filename}
            </div>
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[var(--border-hairline)] text-xs">
              <div>
                <div className="text-[10px] text-[var(--ink-muted)]">File Size</div>
                <div className="font-semibold tabular-nums">{ds.size_mb} MB</div>
              </div>
              <div>
                <div className="text-[10px] text-[var(--ink-muted)]">Raw Rows</div>
                <div className="font-semibold tabular-nums">{formatNumber(ds.raw_rows)}</div>
              </div>
              <div>
                <div className="text-[10px] text-[var(--ink-muted)]">Columns</div>
                <div className="font-semibold tabular-nums">{formatNumber(ds.raw_cols)}</div>
              </div>
            </div>
          </Card>
        ))}
      </div>

      {loading && <LoadingPanel message="Loading raw data quality profile..." />}
      {error && <ErrorPanel error={error} onRetry={loadReport} />}

      {report && !loading && (
        <>
          {/* Integrity & Relational Grain Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <KpiCard
              label="Unique collision_index"
              value={formatNumber(report.integrity.unique_collision_index)}
              subtext="1:1 primary key count"
              tone="accent"
            />
            <KpiCard
              label="Duplicate collision_index"
              value={formatNumber(report.integrity.duplicate_collision_index)}
              subtext="Exact key collisions"
              tone="neutral"
            />
            <KpiCard
              label="Orphan Casualties / Vehicles"
              value={`${report.integrity.orphan_casualties} / ${report.integrity.orphan_vehicles}`}
              subtext="Unmatched foreign keys"
              tone="slight"
            />
            <KpiCard
              label="Valid GB Coordinates"
              value={formatNumber(report.integrity.coordinates.valid)}
              subtext={`${formatNumber(report.integrity.coordinates.null)} null · ${formatNumber(report.integrity.coordinates.out_of_bounds)} out-of-bounds`}
              tone="accent"
            />
            <KpiCard
              label="Pipeline Runtime"
              value={`${report.duration_sec}s`}
              subtext={`Study period: ${report.study_period}`}
              tone="neutral"
            />
          </div>

          {/* Relational Schema + Missingness Bar Chart */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <Card className="lg:col-span-5 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">Relational Grain Architecture</h3>
                <Badge tone="accent">1 : N Safe</Badge>
              </div>
              <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
                Because one collision can involve multiple vehicles and multiple casualties, directly joining all three raw tables inflates collision counts. RoadSafe keeps all three tables normalized and uses a verified 1:1{" "}
                <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">collision_agg</code> summary table.
              </p>
              <div className="space-y-2 pt-1 text-xs">
                <div className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3 flex items-center justify-between">
                  <div>
                    <div className="font-semibold">COLLISIONS (Parent)</div>
                    <div className="text-[11px] text-[var(--ink-muted)] font-mono">PK: collision_index</div>
                  </div>
                  <div className="font-semibold tabular-nums">
                    {formatNumber(report.raw_profiles.collisions.row_count)} rows
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-md border border-[var(--border-hairline)] p-3">
                    <div className="font-semibold">CASUALTIES (1 : N)</div>
                    <div className="text-[11px] text-[var(--ink-muted)] font-mono">FK: collision_index</div>
                    <div className="mt-1 font-semibold tabular-nums">
                      {formatNumber(report.raw_profiles.casualties.row_count)} rows
                    </div>
                  </div>
                  <div className="rounded-md border border-[var(--border-hairline)] p-3">
                    <div className="font-semibold">VEHICLES (1 : N)</div>
                    <div className="text-[11px] text-[var(--ink-muted)] font-mono">FK: collision_index</div>
                    <div className="mt-1 font-semibold tabular-nums">
                      {formatNumber(report.raw_profiles.vehicles.row_count)} rows
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2 text-[11px] text-emerald-700 dark:text-emerald-300 pt-1">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  <span>
                    Verified: collision_agg contains exactly {formatNumber(report.integrity.collision_agg_rows)} unique collision rows.
                  </span>
                </div>
              </div>
            </Card>

            <div className="lg:col-span-7">
              <ChartCard
                title={`Top Missing & Sentinel (-1) Columns — ${activeTable}`}
                subtitle="Combined SQL NULLs and STATS19 -1 ('Data missing or out of range') percentage"
                grain="Raw CSV audit"
                rightSlot={
                  <div className="flex rounded-md border border-[var(--border-hairline)] overflow-hidden text-xs">
                    {(["collisions", "casualties", "vehicles"] as const).map((t) => (
                      <button
                        key={t}
                        onClick={() => setActiveTable(t)}
                        className={`px-2.5 py-1 capitalize ${
                          activeTable === t
                            ? "bg-[var(--accent-primary)] text-white font-medium"
                            : "bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
                        }`}
                      >
                        {t}
                      </button>
                    ))}
                  </div>
                }
                interpretation={
                  topMissingCols.length > 0
                    ? `In raw ${activeTable}, '${topMissingCols[0].column}' exhibits the highest effective missingness (${topMissingCols[0].effective_missing_pct}%), driven primarily by STATS19 -1 sentinel coding rather than blank CSV cells.`
                    : `No missing or -1 sentinel values detected in ${activeTable}.`
                }
              >
                <EChart
                  height={270}
                  option={{
                    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                    grid: { left: 12, right: 24, top: 12, bottom: 28, containLabel: true },
                    xAxis: {
                      type: "value",
                      name: "% Missing / -1",
                      max: 100,
                      axisLabel: { formatter: "{value}%" },
                    },
                    yAxis: {
                      type: "category",
                      inverse: true,
                      data: topMissingCols.map((c) => c.column),
                      axisLabel: { fontSize: 10, width: 175, overflow: "truncate" },
                    },
                    series: [
                      {
                        name: "Effective Missing %",
                        type: "bar",
                        data: topMissingCols.map((c) => c.effective_missing_pct),
                        itemStyle: { color: "#1D4ED8", borderRadius: [0, 3, 3, 0] },
                      },
                    ],
                  }}
                />
              </ChartCard>
            </div>
          </div>

          {/* Full Column Profile Table */}
          <Card className="p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold capitalize">
                  Column-Level Schema & Quality Profile — {activeTable}
                </h3>
                <p className="text-xs text-[var(--ink-muted)]">
                  {formatNumber(activeProfile?.row_count)} rows × {activeProfile?.column_count} columns · Exact duplicate rows:{" "}
                  {formatNumber(activeProfile?.exact_duplicate_rows)}
                </p>
              </div>
            </div>
            <div className="overflow-x-auto max-h-96 border border-[var(--border-hairline)] rounded-md">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)] sticky top-0">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Column Name</th>
                    <th className="px-3 py-2 font-semibold">DuckDB Type</th>
                    <th className="px-3 py-2 font-semibold text-right">SQL Nulls</th>
                    <th className="px-3 py-2 font-semibold text-right">-1 Sentinels</th>
                    <th className="px-3 py-2 font-semibold text-right">Total Missing %</th>
                    <th className="px-3 py-2 font-semibold text-right">Approx. Distinct</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)]">
                  {(activeProfile?.columns || []).map((col) => (
                    <tr key={col.column} className="hover:bg-[var(--bg-subtle)]/60">
                      <td className="px-3 py-1.5 font-mono text-[11px]">{col.column}</td>
                      <td className="px-3 py-1.5 text-[var(--ink-muted)]">{col.dtype}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(col.null_count)}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(col.sentinel_neg1_count)}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums font-medium">
                        {col.effective_missing_pct.toFixed(2)}%
                      </td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(col.approx_distinct)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
