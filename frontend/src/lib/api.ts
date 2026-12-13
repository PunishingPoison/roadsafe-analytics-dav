import type { GlobalFilters } from "@/types/analytics";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

function isLocalBrowser(): boolean {
  if (typeof window === "undefined") return false;
  const h = window.location.hostname;
  return h === "localhost" || h === "127.0.0.1";
}

function shouldUseLiveBackend(): boolean {
  if (process.env.NEXT_PUBLIC_STATIC_MODE === "true") return false;
  if (typeof window !== "undefined") {
    return isLocalBrowser() || Boolean(process.env.NEXT_PUBLIC_API_URL);
  }
  return false;
}

export function buildFilterQuery(
  filters: GlobalFilters,
  extra?: Record<string, string | number | undefined | null>
): string {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      params.set(k, String(v));
    }
  });
  if (extra) {
    Object.entries(extra).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        params.set(k, String(v));
      }
    });
  }
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

async function fetchStaticSnapshot<T>(
  path: string,
  filters: GlobalFilters,
  extra?: Record<string, string | number | undefined | null>
): Promise<T> {
  const tag = filters.year ? String(filters.year) : "all";
  let file = "";

  if (path === "/api/data/status") file = "/static-api/data-status.json";
  else if (path === "/api/data/quality") file = "/static-api/data-quality.json";
  else if (path === "/api/overview/kpis") file = `/static-api/overview-${tag}.json`;
  else if (path === "/api/analytics/temporal") file = `/static-api/temporal-${tag}.json`;
  else if (path === "/api/analytics/severity" || path === "/api/analytics/casualties")
    file = `/static-api/severity-${tag}.json`;
  else if (path === "/api/analytics/environment" || path === "/api/analytics/vehicles")
    file = `/static-api/environment-${tag}.json`;
  else if (path === "/api/analytics/geographic") file = `/static-api/geographic-${tag}.json`;
  else if (path === "/api/analytics/statistics" || path === "/api/analytics/correlation")
    file = `/static-api/statistics-${tag}.json`;
  else if (path === "/api/exports/list") file = "/static-api/exports-list.json";
  else if (path === "/api/explorer/records") {
    const ds = String(extra?.dataset || "collisions");
    const res = await fetch(`/static-api/explorer-${ds}.json`);
    if (!res.ok) throw new Error("Static explorer snapshot missing.");
    const snap = await res.json();
    let rows: Array<Record<string, unknown>> = snap.rows || [];

    if (filters.year) {
      rows = rows.filter((r) => !("year" in r) || Number(r.year) === filters.year);
    }
    const q = extra?.search ? String(extra.search).trim().toLowerCase() : "";
    if (q) {
      rows = rows.filter((r) =>
        Object.values(r).some((v) => String(v ?? "").toLowerCase().includes(q))
      );
    }
    const sortBy = extra?.sort_by ? String(extra.sort_by) : "";
    const sortDir = extra?.sort_dir === "desc" ? -1 : 1;
    if (sortBy) {
      rows = [...rows].sort((a, b) => {
        const av = a[sortBy];
        const bv = b[sortBy];
        if (av === bv) return 0;
        if (av === null || av === undefined) return 1;
        if (bv === null || bv === undefined) return -1;
        return String(av).localeCompare(String(bv), undefined, { numeric: true }) * sortDir;
      });
    }
    const page = Number(extra?.page || 1);
    const pageSize = Number(extra?.page_size || 25);
    const start = (page - 1) * pageSize;
    return {
      ...snap,
      total_matching: rows.length,
      page,
      page_size: pageSize,
      rows: rows.slice(start, start + pageSize),
    } as T;
  }

  if (!file) {
    throw new Error(`No static snapshot mapped for ${path}`);
  }
  const res = await fetch(file);
  if (!res.ok) throw new Error(`Failed to load static snapshot ${file}`);
  return res.json() as Promise<T>;
}

export async function apiGet<T>(
  path: string,
  filters: GlobalFilters = {},
  extra?: Record<string, string | number | undefined | null>
): Promise<T> {
  if (shouldUseLiveBackend()) {
    try {
      const qs = buildFilterQuery(filters, extra);
      const res = await fetch(`${API_BASE}${path}${qs}`, { cache: "no-store" });
      if (res.ok) {
        return res.json() as Promise<T>;
      }
    } catch {
      // Fall back transparently to static precomputed snapshots when local FastAPI is offline
    }
  }
  return fetchStaticSnapshot<T>(path, filters, extra);
}

export async function apiPost<T>(path: string): Promise<T> {
  if (!shouldUseLiveBackend()) {
    throw new Error(
      "Live pipeline/export generation requires running the local FastAPI + DuckDB backend (start.bat). Viewing precomputed STATS19 analytics works natively here."
    );
  }
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export function getExportDownloadUrl(filename: string): string {
  return `${API_BASE}/api/exports/download/${encodeURIComponent(filename)}`;
}

export function getFilteredExportUrl(
  dataset: "collisions" | "casualties" | "vehicles",
  fmt: "csv" | "parquet",
  filters: GlobalFilters
): string {
  const qs = buildFilterQuery(filters, { dataset, fmt });
  return `${API_BASE}/api/exports/filtered${qs}`;
}
