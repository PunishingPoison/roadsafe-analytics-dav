"use client";

import React, { useCallback, useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";

interface TemporalResponse {
  grain: string;
  yearly: Array<{ year: number; total: number; fatal: number; serious: number; slight: number }>;
  monthly_series: Array<{ period: string; total: number; fatal: number; serious: number; slight: number }>;
  monthly_calendar: Array<{ month: number; month_name: string; total: number; fatal: number; serious: number; slight: number }>;
  day_of_week: Array<{ day: string; total: number; fatal: number; serious: number; slight: number }>;
  hourly: Array<{ hour: number; total: number; fatal: number; serious: number; slight: number }>;
  weekday_vs_weekend: Array<{
    group: string;
    collisions: number;
    fatal: number;
    serious: number;
    casualties: number;
    fatal_pct: number;
    per_day_norm: number;
  }>;
  seasonal: Array<{ season: string; total: number; fatal: number; serious: number; slight: number }>;
  weekday_hour_heatmap: {
    days: string[];
    hours: number[];
    cells: Array<[number, number, number]>;
  };
}

export default function TemporalPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<TemporalResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<TemporalResponse>("/api/analytics/temporal", filters);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load temporal analysis.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingPanel message="Computing temporal distributions..." />;
  if (error || !data) return <ErrorPanel error={error || "No temporal data."} onRetry={loadData} />;

  const peakHour = data.hourly.reduce((a, b) => (b.total > a.total ? b : a), data.hourly[0]);
  const maxHeat = Math.max(1, ...data.weekday_hour_heatmap.cells.map((c) => c[2]));

  return (
    <div className="space-y-6">
      {/* Row 1: Chronological Monthly Area + Yearly Severity Stacked */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8">
          <ChartCard
            title="Chronological Monthly Collision Trend"
            subtitle="Multi-year monthly time series (YYYY-MM)"
            grain="Collision grain"
            interpretation="Seasonal oscillations recur each year with winter troughs (January–February) and autumn peaks (September–November)."
          >
            <EChart
              height={310}
              option={{
                tooltip: { trigger: "axis" },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 56, right: 20, top: 38, bottom: 45 },
                xAxis: {
                  type: "category",
                  data: data.monthly_series.map((m) => m.period),
                  axisLabel: { rotate: 35, fontSize: 10 },
                },
                yAxis: { type: "value", name: "Collisions" },
                series: [
                  {
                    name: "Total Collisions",
                    type: "line",
                    data: data.monthly_series.map((m) => m.total),
                    areaStyle: { color: "rgba(29, 78, 216, 0.12)" },
                    itemStyle: { color: "#1D4ED8" },
                    lineStyle: { width: 2 },
                  },
                  {
                    name: "Serious + Fatal",
                    type: "line",
                    data: data.monthly_series.map((m) => m.fatal + m.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                    lineStyle: { width: 1.75 },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-4">
          <ChartCard
            title="Yearly Severity Composition"
            subtitle="Stacked severity counts per year"
            grain="Collision grain"
            interpretation="Stacked severity bars show year-to-year stability in the proportion of Fatal, Serious, and Slight incidents."
          >
            <EChart
              height={310}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 56, right: 14, top: 38, bottom: 28 },
                xAxis: { type: "category", data: data.yearly.map((y) => String(y.year)) },
                yAxis: { type: "value" },
                series: [
                  {
                    name: "Fatal",
                    type: "bar",
                    stack: "sev",
                    data: data.yearly.map((y) => y.fatal),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                  },
                  {
                    name: "Serious",
                    type: "bar",
                    stack: "sev",
                    data: data.yearly.map((y) => y.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                  },
                  {
                    name: "Slight",
                    type: "bar",
                    stack: "sev",
                    data: data.yearly.map((y) => y.slight),
                    itemStyle: { color: SEVERITY_COLORS.Slight },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Row 2: Hourly Line + Day of Week Grouped Bar */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6">
          <ChartCard
            title="Hour-of-Day Collision & Severity Curve"
            subtitle="24-hour diurnal pattern across collisions"
            grain="Collision grain"
            interpretation={
              peakHour
                ? `Collision volume peaks at ${String(peakHour.hour).padStart(2, "0")}:00 (${formatNumber(peakHour.total)} collisions), reflecting evening commuter traffic convergence.`
                : undefined
            }
          >
            <EChart
              height={300}
              option={{
                tooltip: { trigger: "axis" },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 56, right: 18, top: 36, bottom: 28 },
                xAxis: {
                  type: "category",
                  data: data.hourly.map((h) => `${String(h.hour).padStart(2, "0")}:00`),
                },
                yAxis: { type: "value", name: "Collisions" },
                series: [
                  {
                    name: "Slight",
                    type: "line",
                    areaStyle: { color: "rgba(2, 132, 199, 0.12)" },
                    data: data.hourly.map((h) => h.slight),
                    itemStyle: { color: SEVERITY_COLORS.Slight },
                  },
                  {
                    name: "Serious",
                    type: "line",
                    data: data.hourly.map((h) => h.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                  },
                  {
                    name: "Fatal",
                    type: "line",
                    data: data.hourly.map((h) => h.fatal),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-6">
          <ChartCard
            title="Day-of-Week Distribution"
            subtitle="Monday through Sunday ordered collision breakdown"
            grain="Collision grain"
            interpretation="Friday consistently leads weekly collision totals due to combined commuter and leisure travel, whereas Sunday exhibits lower volume."
          >
            <EChart
              height={300}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 56, right: 18, top: 36, bottom: 28 },
                xAxis: {
                  type: "category",
                  data: data.day_of_week.map((d) => d.day.slice(0, 3)),
                },
                yAxis: { type: "value" },
                series: [
                  {
                    name: "Fatal",
                    type: "bar",
                    stack: "dow",
                    data: data.day_of_week.map((d) => d.fatal),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                  },
                  {
                    name: "Serious",
                    type: "bar",
                    stack: "dow",
                    data: data.day_of_week.map((d) => d.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                  },
                  {
                    name: "Slight",
                    type: "bar",
                    stack: "dow",
                    data: data.day_of_week.map((d) => d.slight),
                    itemStyle: { color: SEVERITY_COLORS.Slight },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Row 3: Weekday vs Weekend + Seasonal + 7x24 Heatmap */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-5 p-5 space-y-4">
          <div>
            <h3 className="text-sm font-semibold">Weekday vs. Weekend & Seasonal Summary</h3>
            <p className="text-xs text-[var(--ink-muted)]">
              Normalized per-day collision rate and fatal collision share
            </p>
          </div>

          <div className="overflow-x-auto border border-[var(--border-hairline)] rounded-md">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)]">
                <tr>
                  <th className="px-3 py-2 font-semibold">Group</th>
                  <th className="px-3 py-2 font-semibold text-right">Collisions</th>
                  <th className="px-3 py-2 font-semibold text-right">Normalized / Day</th>
                  <th className="px-3 py-2 font-semibold text-right">Fatal %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)]">
                {data.weekday_vs_weekend.map((w) => (
                  <tr key={w.group}>
                    <td className="px-3 py-2 font-medium">{w.group}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{formatNumber(w.collisions)}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{formatNumber(w.per_day_norm)}</td>
                    <td className="px-3 py-2 text-right tabular-nums font-medium text-[#DC2626]">
                      {w.fatal_pct.toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <EChart
            height={175}
            option={{
              tooltip: { trigger: "axis" },
              grid: { left: 54, right: 16, top: 18, bottom: 24 },
              xAxis: { type: "category", data: data.seasonal.map((s) => s.season) },
              yAxis: { type: "value" },
              series: [
                {
                  name: "Collisions",
                  type: "bar",
                  barMaxWidth: 36,
                  data: data.seasonal.map((s) => s.total),
                  itemStyle: { color: "#0D9488", borderRadius: [4, 4, 0, 0] },
                },
              ],
            }}
          />
        </Card>

        <div className="lg:col-span-7">
          <ChartCard
            title="Day-of-Week × Hour-of-Day Time Heatmap"
            subtitle="Collision density across all 168 weekly hour slots"
            grain="Collision grain"
            interpretation="Distinct bimodal rush-hour bands (08:00 and 16:00–18:00) dominate Monday–Friday, shifting to a single midday-afternoon plateau on weekends."
          >
            <EChart
              height={320}
              option={{
                tooltip: {
                  position: "top",
                  formatter: (p: unknown) => {
                    const item = p as { value: [number, number, number] };
                    const day = data.weekday_hour_heatmap.days[item.value[1]];
                    return `${day} ${String(item.value[0]).padStart(2, "0")}:00<br/>Collisions: ${formatNumber(item.value[2])}`;
                  },
                },
                grid: { left: 82, right: 20, top: 14, bottom: 48 },
                xAxis: {
                  type: "category",
                  data: data.weekday_hour_heatmap.hours.map((h) => `${h}h`),
                  splitArea: { show: true },
                  axisLabel: { fontSize: 10 },
                },
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.weekday_hour_heatmap.days,
                  splitArea: { show: true },
                  axisLabel: { fontSize: 11 },
                },
                visualMap: {
                  min: 0,
                  max: maxHeat,
                  calculable: true,
                  orient: "horizontal",
                  left: "center",
                  bottom: 0,
                  itemWidth: 12,
                  itemHeight: 140,
                  inRange: {
                    color: ["#EFF6FF", "#93C5FD", "#2563EB", "#1E3A8A"],
                  },
                },
                series: [
                  {
                    name: "Collisions",
                    type: "heatmap",
                    data: data.weekday_hour_heatmap.cells,
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>
    </div>
  );
}
