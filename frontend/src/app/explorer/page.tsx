"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileArchive, Search } from "lucide-react";
import {
  apiGet,
  apiPost,
  getExportDownloadUrl,
  getFilteredExportUrl,
} from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Badge, Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";

interface ExplorerData {
  dataset: string;
  grain: string;
  total_matching: number;
  page: number;
  page_size: number;
  columns: string[];
  rows: Array<Record<string, unknown>>;
}

interface ExportListData {
  exports: Array<{ filename: string; exists: boolean; size_mb: number }>;
  parquet_files: Array<{ filename: string; exists: boolean; size_mb: number }>;
}

export default function ExplorerPage() {
  const { filters } = useAnalytics();
  const [dataset, setDataset] = useState<"collisions" | "casualties" | "vehicles">("collisions");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [sortBy, setSortBy] = useState<string | undefined>(undefined);
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [data, setData] = useState<ExplorerData | null>(null);
  const [exportsList, setExportsList] = useState<ExportListData | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [search]);

  useEffect(() => {
    setPage(1);
    setSortBy(undefined);
  }, [dataset, filters]);

  const loadRecords = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<ExplorerData>("/api/explorer/records", filters, {
        dataset,
        page,
        page_size: 25,
        search: debouncedSearch || undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
      });
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to query explorer records.");
    } finally {
      setLoading(false);
    }
  }, [dataset, page, debouncedSearch, sortBy, sortDir, filters]);

  const loadExports = useCallback(async () => {
    try {
      const res = await apiGet<ExportListData>("/api/exports/list");
      setExportsList(res);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadRecords();
  }, [loadRecords]);

  useEffect(() => {
    loadExports();
  }, [loadExports]);

  const handleGenerateExports = async () => {
    setGenerating(true);
    try {
      const res = await apiPost<ExportListData>("/api/exports/generate");
      setExportsList(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to generate Power BI exports.");
    } finally {
      setGenerating(false);
    }
  };

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("asc");
    }
  };

  const totalPages = data ? Math.max(1, Math.ceil(data.total_matching / data.page_size)) : 1;

  return (
    <div className="space-y-6">
      {/* Server-Side Explorer Controls */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex rounded-md border border-[var(--border-hairline)] overflow-hidden text-xs">
              {(["collisions", "casualties", "vehicles"] as const).map((ds) => (
                <button
                  key={ds}
                  onClick={() => setDataset(ds)}
                  className={`px-3 py-1.5 capitalize ${
                    dataset === ds
                      ? "bg-[var(--accent-primary)] text-white font-medium"
                      : "bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
                  }`}
                >
                  {ds}
                </button>
              ))}
            </div>
            {data && <Badge tone="accent">{data.grain}</Badge>}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="h-3.5 w-3.5 text-[var(--ink-muted)] absolute left-2.5 top-2" />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search index, force, type..."
                className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] pl-8 pr-3 py-1.5 text-xs w-60"
              />
            </div>

            <a
              href={getFilteredExportUrl(dataset, "csv", filters)}
              className="inline-flex items-center gap-1 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs font-medium hover:bg-[var(--bg-subtle)]"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Filtered CSV</span>
            </a>
            <a
              href={getFilteredExportUrl(dataset, "parquet", filters)}
              className="inline-flex items-center gap-1 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs font-medium hover:bg-[var(--bg-subtle)]"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Filtered Parquet</span>
            </a>
          </div>
        </div>

        {error && <ErrorPanel error={error} onRetry={loadRecords} />}
        {loading && <LoadingPanel message="Fetching server-side paginated rows from DuckDB..." />}

        {data && !loading && (
          <>
            <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
              <span>
                Showing page <strong>{data.page}</strong> of{" "}
                <strong>{formatNumber(totalPages)}</strong> ({formatNumber(data.total_matching)} matching records)
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-[var(--border-hairline)] px-2.5 py-1 disabled:opacity-40"
                >
                  Prev
                </button>
                <button
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded border border-[var(--border-hairline)] px-2.5 py-1 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>

            <div className="overflow-x-auto border border-[var(--border-hairline)] rounded-md">
              <table className="w-full text-left text-xs whitespace-nowrap">
                <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)]">
                  <tr>
                    {data.columns.map((col) => (
                      <th
                        key={col}
                        onClick={() => toggleSort(col)}
                        className="px-3 py-2 font-semibold cursor-pointer hover:text-[var(--ink-primary)]"
                      >
                        {col} {sortBy === col ? (sortDir === "asc" ? "↑" : "↓") : ""}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)]">
                  {data.rows.map((row, rIdx) => (
                    <tr key={rIdx} className="hover:bg-[var(--bg-subtle)]/60">
                      {data.columns.map((col) => (
                        <td key={col} className="px-3 py-1.5 font-mono text-[11px] tabular-nums">
                          {row[col] === null || row[col] === undefined ? "—" : String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Card>

      {/* Power BI Preparation & Export Section */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold">
              Power BI Clean Dataset & Star-Schema Export Center
            </h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Generates normalized cleaned CSVs, summary tables, relationship documentation, and a ZIP bundle for building your separate Power BI dashboard.
            </p>
          </div>
          <button
            onClick={handleGenerateExports}
            disabled={generating}
            className="inline-flex items-center gap-1.5 rounded-md bg-[var(--accent-primary)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
          >
            <FileArchive className="h-3.5 w-3.5" />
            <span>{generating ? "Generating Export Package..." : "Generate All Power BI Exports"}</span>
          </button>
        </div>

        {exportsList && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {exportsList.exports.map((f) => (
              <div
                key={f.filename}
                className="flex items-center justify-between rounded-md border border-[var(--border-hairline)] px-3 py-2 text-xs"
              >
                <div className="min-w-0 pr-2">
                  <div className="font-mono text-[11px] truncate" title={f.filename}>
                    {f.filename}
                  </div>
                  <div className="text-[10px] text-[var(--ink-muted)]">
                    {f.exists ? `${f.size_mb} MB ready` : "Not generated yet"}
                  </div>
                </div>
                {f.exists && (
                  <a
                    href={getExportDownloadUrl(f.filename)}
                    className="inline-flex items-center gap-1 rounded border border-[var(--border-hairline)] px-2 py-1 text-[11px] font-medium text-[var(--accent-primary)] hover:bg-[var(--accent-soft)] shrink-0"
                  >
                    <Download className="h-3 w-3" />
                    <span>Download</span>
                  </a>
                )}
              </div>
            ))}
            {exportsList.parquet_files.map((f) => (
              <div
                key={f.filename}
                className="flex items-center justify-between rounded-md border border-[var(--border-hairline)] bg-[var(--bg-subtle)]/50 px-3 py-2 text-xs"
              >
                <div className="min-w-0 pr-2">
                  <div className="font-mono text-[11px] truncate">{f.filename}</div>
                  <div className="text-[10px] text-[var(--ink-muted)]">
                    Parquet · {f.exists ? `${f.size_mb} MB` : "Pending"}
                  </div>
                </div>
                {f.exists && (
                  <a
                    href={getExportDownloadUrl(f.filename)}
                    className="inline-flex items-center gap-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2 py-1 text-[11px] font-medium text-[var(--accent-primary)] hover:bg-[var(--accent-soft)] shrink-0"
                  >
                    <Download className="h-3 w-3" />
                    <span>Parquet</span>
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
