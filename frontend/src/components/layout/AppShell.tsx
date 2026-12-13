"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { clsx } from "clsx";
import {
  Activity,
  BarChart3,
  BookOpen,
  CalendarClock,
  CloudRain,
  Database,
  Filter,
  MapPin,
  Menu,
  Moon,
  RotateCcw,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  Table2,
  X,
} from "lucide-react";
import { WORKFLOW_NAV } from "@/lib/constants";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Badge } from "@/components/ui/primitives";

const ICON_MAP: Record<string, React.ComponentType<{ className?: string }>> = {
  "/data-quality": Database,
  "/preprocessing": SlidersHorizontal,
  "/overview": Activity,
  "/temporal": CalendarClock,
  "/severity": ShieldCheck,
  "/environmental": CloudRain,
  "/geography": MapPin,
  "/statistics": BarChart3,
  "/explorer": Table2,
  "/documentation": BookOpen,
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { filters, setFilter, resetFilters, status, theme, toggleTheme } = useAnalytics();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(true);

  const activeNav =
    WORKFLOW_NAV.flatMap((g) => g.items).find((i) => pathname?.startsWith(i.href)) ||
    WORKFLOW_NAV[0].items[0];

  const activeFilterCount = Object.keys(filters).length;
  const opts = status?.filter_options || {};

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[var(--bg-surface)] border-r border-[var(--border-hairline)]">
      <div>
        <div className="px-4 py-4 border-b border-[var(--border-hairline)]">
          <Link href="/data-quality" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[var(--accent-primary)] text-white font-semibold text-sm">
              RS
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-[var(--ink-primary)]">
                RoadSafe Analytics
              </div>
              <div className="text-[11px] text-[var(--ink-muted)]">
                STATS19 Risk Intelligence · {status?.study_period || "2021–2025"}
              </div>
            </div>
          </Link>
        </div>

        <nav className="px-3 py-3 space-y-4 overflow-y-auto max-h-[calc(100vh-150px)]">
          {WORKFLOW_NAV.map((group) => (
            <div key={group.group}>
              <div className="px-2 pb-1.5 text-[11px] font-semibold text-[var(--ink-muted)]">
                {group.group}
              </div>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = ICON_MAP[item.href] || Activity;
                  const active = pathname === item.href || (pathname === "/" && item.href === "/data-quality");
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={clsx(
                        "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-xs transition-colors",
                        active
                          ? "bg-[var(--accent-soft)] text-[var(--accent-primary)] font-semibold"
                          : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)]"
                      )}
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <div className="min-w-0 flex-1 truncate">
                        <span>{item.label}</span>
                      </div>
                      <span className="text-[10px] text-[var(--ink-muted)] font-normal shrink-0">
                        {item.stage.replace("Stage ", "")}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
      </div>

      <div className="border-t border-[var(--border-hairline)] p-3 flex items-center justify-between gap-2">
        <Badge tone={status?.processed ? "success" : "serious"}>
          {status?.processed ? "DuckDB Ready" : "Pipeline Pending"}
        </Badge>
        <button
          onClick={toggleTheme}
          title="Toggle light/dark theme"
          className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-hairline)] px-2 py-1 text-xs text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
        >
          {theme === "light" ? <Moon className="h-3.5 w-3.5" /> : <Sun className="h-3.5 w-3.5" />}
          <span>{theme === "light" ? "Dark" : "Light"}</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[var(--bg-canvas)] text-[var(--ink-primary)]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 h-full">{SidebarContent}</div>
          <div
            className="flex-1 bg-slate-900/40"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-30 border-b border-[var(--border-hairline)] bg-[var(--bg-surface)]/95 backdrop-blur-xs">
          <div className="max-w-[1440px] mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="lg:hidden rounded-md border border-[var(--border-hairline)] p-1.5 text-[var(--ink-secondary)]"
                aria-label="Open navigation"
              >
                {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
              </button>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium text-[var(--accent-primary)]">
                    {activeNav.stage}
                  </span>
                  <h1 className="text-base sm:text-lg font-semibold tracking-tight text-[var(--ink-primary)]">
                    {activeNav.label}
                  </h1>
                </div>
                <p className="text-xs text-[var(--ink-muted)] hidden sm:block">
                  {activeNav.description}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setFiltersOpen((o) => !o)}
                className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs font-medium text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
              >
                <Filter className="h-3.5 w-3.5" />
                <span>Filters{activeFilterCount > 0 ? ` (${activeFilterCount})` : ""}</span>
              </button>
              {activeFilterCount > 0 && (
                <button
                  onClick={resetFilters}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--border-hairline)] px-2.5 py-1.5 text-xs font-medium text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  <span>Reset</span>
                </button>
              )}
            </div>
          </div>

          {/* Collapsible Global Filter Bar */}
          {filtersOpen && (
            <div className="border-t border-[var(--border-hairline)] bg-[var(--bg-canvas)]">
              <div className="max-w-[1440px] mx-auto px-4 sm:px-6 py-2.5 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2">
                <select
                  aria-label="Filter by Year"
                  value={filters.year ?? ""}
                  onChange={(e) =>
                    setFilter("year", e.target.value ? Number(e.target.value) : undefined)
                  }
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">All Years (2021–2025)</option>
                  {(opts.years || [2021, 2022, 2023, 2024, 2025]).map((y) => (
                    <option key={y} value={y}>
                      Year: {y}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by Severity"
                  value={filters.severity ?? ""}
                  onChange={(e) =>
                    setFilter("severity", e.target.value ? Number(e.target.value) : undefined)
                  }
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">All Severities</option>
                  <option value="1">Fatal (1)</option>
                  <option value="2">Serious (2)</option>
                  <option value="3">Slight (3)</option>
                </select>

                <select
                  aria-label="Filter by Region"
                  value={filters.region ?? ""}
                  onChange={(e) => setFilter("region", e.target.value || undefined)}
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">All GB Regions</option>
                  {(opts.regions || []).map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by Weather"
                  value={filters.weather ?? ""}
                  onChange={(e) => setFilter("weather", e.target.value || undefined)}
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">All Weather</option>
                  {(opts.weathers || []).map((w) => (
                    <option key={w} value={w}>
                      {w}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by Road Surface"
                  value={filters.road_surface ?? ""}
                  onChange={(e) => setFilter("road_surface", e.target.value || undefined)}
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">All Road Surfaces</option>
                  {(opts.road_surfaces || []).map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by Urban or Rural"
                  value={filters.urban_rural ?? ""}
                  onChange={(e) => setFilter("urban_rural", e.target.value || undefined)}
                  className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-xs text-[var(--ink-primary)]"
                >
                  <option value="">Urban & Rural</option>
                  {(opts.urban_rural || ["Urban", "Rural"]).map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}
        </header>

        <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 sm:px-6 py-6">
          {children}
        </main>
      </div>
    </div>
  );
}
