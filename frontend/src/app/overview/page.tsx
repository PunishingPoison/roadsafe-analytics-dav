"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";
import { apiGet } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatDecimal, formatNumber, formatPercent } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Card, ErrorPanel, KpiCard, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";
import type { OverviewResponse } from "@/types/analytics";

export default function OverviewPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<OverviewResponse>("/api/overview/kpis", filters);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load overview KPIs.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingPanel message="Computing collision-grain KPIs..." />;
  if (error || !data) return <ErrorPanel error={error || "No data available."} onRetry={loadData} />;

  const k = data.kpis;

  return (
    <div className="space-y-6">
      {/* KPI Strip — Gestalt Proximity */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        <KpiCard
          label="Total Collisions"
          value={formatNumber(k.total_collisions)}
          subtext={`${formatNumber(k.total_vehicles)} vehicles involved`}
          tone="accent"
        />
        <KpiCard
          label="Total Casualties"
          value={formatNumber(k.total_casualties)}
          subtext="All injury severities"
          tone="neutral"
        />
        <KpiCard
          label="Fatal Casualties"
          value={formatNumber(k.fatal_casualties)}
          subtext={`In ${formatNumber(k.fatal_collisions)} fatal crashes`}
          tone="fatal"
        />
        <KpiCard
          label="Serious Casualties"
          value={formatNumber(k.serious_casualties)}
          subtext={`${formatNumber(k.serious_collisions)} serious crashes`}
          tone="serious"
        />
        <KpiCard
          label="Slight Casualties"
          value={formatNumber(k.slight_casualties)}
          subtext={`${formatNumber(k.slight_collisions)} slight crashes`}
          tone="slight"
        />
        <KpiCard
          label="Avg Casualties / Crash"
          value={formatDecimal(k.avg_casualties_per_collision, 2)}
          subtext="Casualties / unique collisions"
          tone="neutral"
        />
        <KpiCard
          label="Fatal Collision %"
          value={formatPercent(k.fatal_collision_pct, 2)}
          subtext={`KSI share: ${formatPercent(k.ksi_collision_pct, 1)}`}
          tone="fatal"
        />
      </div>

      {/* Automated Key Observations */}
      <Card className="p-5 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[var(--accent-primary)]" />
            <h2 className="text-sm font-semibold">
              Automated Data-Driven Observations
            </h2>
          </div>
          <Link
            href="/temporal"
            className="inline-flex items-center gap-1 text-xs font-medium text-[var(--accent-primary)] hover:underline"
          >
            <span>Explore Temporal Trends</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <ul className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs text-[var(--ink-secondary)]">
          {data.key_observations.map((obs, idx) => (
            <li
              key={idx}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-subtle)] px-3 py-2 leading-relaxed"
            >
              {obs}
            </li>
          ))}
        </ul>
      </Card>

      {/* Main Trend & Severity Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8">
          <ChartCard
            title="Annual Collision & Casualty Trajectory"
            subtitle="Unique collisions vs. total casualties with Year-over-Year change"
            grain="Collision + 1:1 Agg Grain"
            interpretation="Collisions and casualties move closely together (~1.27 casualties per collision). Inspect tooltips for exact YoY percentage shifts."
          >
            <EChart
              height={310}
              option={{
                tooltip: { trigger: "axis" },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 60, right: 24, top: 38, bottom: 32 },
                xAxis: {
                  type: "category",
                  data: data.yearly_trend.map((y) => String(y.year)),
                },
                yAxis: {
                  type: "value",
                  name: "Records",
                },
                series: [
                  {
                    name: "Unique Collisions",
                    type: "bar",
                    barMaxWidth: 40,
                    data: data.yearly_trend.map((y) => y.collisions),
                    itemStyle: { color: "#1D4ED8", borderRadius: [4, 4, 0, 0] },
                  },
                  {
                    name: "Total Casualties",
                    type: "line",
                    smooth: false,
                    symbolSize: 8,
                    data: data.yearly_trend.map((y) => y.casualties),
                    itemStyle: { color: "#0D9488" },
                    lineStyle: { width: 2.5 },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-4">
          <ChartCard
            title="Collision Severity Share"
            subtitle="Proportional split across Fatal, Serious, Slight"
            grain="Collision grain"
            interpretation={`Fatal collisions represent ${formatPercent(k.fatal_collision_pct)} of all collisions, while Slight collisions form the majority.`}
          >
            <EChart
              height={310}
              option={{
                tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
                legend: { bottom: 0, textStyle: { fontSize: 11 } },
                series: [
                  {
                    name: "Collision Severity",
                    type: "pie",
                    radius: ["48%", "74%"],
                    center: ["50%", "44%"],
                    label: { show: false },
                    data: [
                      {
                        value: k.fatal_collisions,
                        name: "Fatal",
                        itemStyle: { color: SEVERITY_COLORS.Fatal },
                      },
                      {
                        value: k.serious_collisions,
                        name: "Serious",
                        itemStyle: { color: SEVERITY_COLORS.Serious },
                      },
                      {
                        value: k.slight_collisions,
                        name: "Slight",
                        itemStyle: { color: SEVERITY_COLORS.Slight },
                      },
                    ],
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Monthly + Top Regions + Hotspot Scatter Preview */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-4">
          <ChartCard
            title="Monthly Collision Volume"
            subtitle="Aggregated calendar-month totals"
            grain="Collision grain"
            interpretation="Autumn and late-summer months (September–November) typically record elevated collision volume as daylight hours shorten."
          >
            <EChart
              height={280}
              option={{
                tooltip: { trigger: "axis" },
                grid: { left: 54, right: 16, top: 18, bottom: 28 },
                xAxis: {
                  type: "category",
                  data: data.monthly_distribution.map((m) => m.month_name),
                },
                yAxis: { type: "value" },
                series: [
                  {
                    name: "Collisions",
                    type: "bar",
                    data: data.monthly_distribution.map((m) => m.collisions),
                    itemStyle: { color: "#0284C7", borderRadius: [3, 3, 0, 0] },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-4">
          <ChartCard
            title="Top Great Britain Regions"
            subtitle="Collision count by police-force region"
            grain="Collision grain"
            interpretation="Urbanized regions such as London and the South East register the highest absolute incident counts due to traffic density."
          >
            <EChart
              height={280}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                grid: { left: 135, right: 20, top: 12, bottom: 26 },
                xAxis: { type: "value" },
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.top_regions.slice(0, 8).map((r) => r.region),
                  axisLabel: { fontSize: 10 },
                },
                series: [
                  {
                    name: "Collisions",
                    type: "bar",
                    data: data.top_regions.slice(0, 8).map((r) => r.collisions),
                    itemStyle: { color: "#1D4ED8", borderRadius: [0, 3, 3, 0] },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-4">
          <ChartCard
            title="GB Coordinate Density Preview"
            subtitle="Binned valid WGS84 grid cells (0.1° resolution)"
            grain="Collision grain"
            rightSlot={
              <Link
                href="/geography"
                className="text-xs font-medium text-[var(--accent-primary)] hover:underline"
              >
                Open Full Map
              </Link>
            }
            interpretation="Spatial density concentrates along major metropolitan corridors (London, Birmingham, Manchester, Leeds, Central Belt Scotland)."
          >
            <EChart
              height={280}
              option={{
                tooltip: {
                  trigger: "item",
                  formatter: (p: unknown) => {
                    const item = p as { value: [number, number, number, number] };
                    return `Lon ${item.value[0]}°, Lat ${item.value[1]}°<br/>Collisions: ${formatNumber(item.value[2])}<br/>Fatal: ${formatNumber(item.value[3])}`;
                  },
                },
                grid: { left: 42, right: 18, top: 14, bottom: 28 },
                xAxis: { type: "value", name: "Lon", min: -7.5, max: 2.0, axisLabel: { fontSize: 10 } },
                yAxis: { type: "value", name: "Lat", min: 49.8, max: 59.5, axisLabel: { fontSize: 10 } },
                series: [
                  {
                    type: "scatter",
                    symbolSize: (val: number[]) => Math.max(4, Math.min(18, Math.sqrt(val[2]) / 4)),
                    data: data.hotspot_preview.map((h) => [h.lng, h.lat, h.collisions, h.fatal]),
                    itemStyle: { color: "rgba(29, 78, 216, 0.55)" },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Most Frequent Conditions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { title: "Top Weather Conditions", rows: data.frequent_conditions.weather },
          { title: "Top Road Surface Conditions", rows: data.frequent_conditions.road_surface },
          { title: "Top Lighting Conditions", rows: data.frequent_conditions.lighting },
        ].map((block) => (
          <Card key={block.title} className="p-4 space-y-2.5">
            <h3 className="text-xs font-semibold text-[var(--ink-primary)]">{block.title}</h3>
            <div className="space-y-1.5">
              {block.rows.map((r) => {
                const share = k.total_collisions ? (r.count / k.total_collisions) * 100 : 0;
                return (
                  <div key={r.label} className="space-y-0.5 text-xs">
                    <div className="flex justify-between">
                      <span className="text-[var(--ink-secondary)] truncate pr-2">{r.label}</span>
                      <span className="font-medium tabular-nums shrink-0">
                        {formatNumber(r.count)} ({share.toFixed(1)}%)
                      </span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-[var(--bg-subtle)] overflow-hidden">
                      <div
                        className="h-full bg-[var(--accent-primary)] rounded-full"
                        style={{ width: `${Math.min(100, share)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
