"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Info } from "lucide-react";
import { apiGet } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";

interface SeverityResponse {
  collision_severity: Array<{ label: string; count: number }>;
  casualty_severity: Array<{ label: string; count: number }>;
  casualties_per_collision: Array<{ bucket: string; collisions: number }>;
  age_histogram: Array<{ bin_start: number; bin_label: string; midpoint: number; count: number }>;
  age_groups: Array<{ age_group: string; total: number; fatal: number; serious: number; slight: number }>;
  age_boxplot_by_severity: Array<{
    category: string;
    min: number;
    q1: number;
    median: number;
    q3: number;
    max: number;
    n: number;
  }>;
  casualty_class: Array<{ label: string; total: number; fatal: number; serious: number; slight: number }>;
  casualty_type: Array<{ label: string; total: number; fatal: number; serious: number; slight: number }>;
  casualty_sex: Array<{ label: string; total: number; fatal: number; serious: number; slight: number }>;
}

const sevColor = (label: string) =>
  SEVERITY_COLORS[label as keyof typeof SEVERITY_COLORS] || "#64748B";

export default function SeverityPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<SeverityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<SeverityResponse>("/api/analytics/severity", filters);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load severity analysis.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingPanel message="Computing severity & casualty distributions..." />;
  if (error || !data) return <ErrorPanel error={error || "No severity data."} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      {/* Methodological Distinction Note */}
      <Card className="p-4 flex items-start gap-3 bg-[var(--accent-soft)]/50">
        <Info className="h-4 w-4 text-[var(--accent-primary)] shrink-0 mt-0.5" />
        <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
          <span className="font-semibold text-[var(--ink-primary)]">
            Collision Severity vs. Casualty Severity:
          </span>{" "}
          Collision severity records the worst injury sustained in an entire incident (collision grain), whereas casualty severity records the injury level of each individual person (casualty grain). One fatal collision can involve multiple casualties of varying severities, so collision totals and casualty totals are never interchangeable.
        </p>
      </Card>

      {/* Row 1: Collision vs Casualty Severity + Casualties per Collision */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <ChartCard
          title="Collision Severity Distribution"
          subtitle="Unique incidents by worst injury"
          grain="Collision grain"
        >
          <EChart
            height={250}
            option={{
              tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
              legend: { bottom: 0, textStyle: { fontSize: 11 } },
              series: [
                {
                  type: "pie",
                  radius: ["48%", "74%"],
                  center: ["50%", "44%"],
                  label: { show: false },
                  data: data.collision_severity.map((d) => ({
                    name: d.label,
                    value: d.count,
                    itemStyle: { color: sevColor(d.label) },
                  })),
                },
              ],
            }}
          />
        </ChartCard>

        <ChartCard
          title="Casualty Severity Distribution"
          subtitle="Individual injured people by severity"
          grain="Casualty grain"
        >
          <EChart
            height={250}
            option={{
              tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
              legend: { bottom: 0, textStyle: { fontSize: 11 } },
              series: [
                {
                  type: "pie",
                  radius: ["48%", "74%"],
                  center: ["50%", "44%"],
                  label: { show: false },
                  data: data.casualty_severity.map((d) => ({
                    name: d.label,
                    value: d.count,
                    itemStyle: { color: sevColor(d.label) },
                  })),
                },
              ],
            }}
          />
        </ChartCard>

        <ChartCard
          title="Casualties per Collision"
          subtitle="Multi-casualty frequency distribution"
          grain="Collision grain"
          interpretation="Most collisions result in a single casualty, with a right-skewed tail of multi-occupant incidents."
        >
          <EChart
            height={250}
            option={{
              tooltip: { trigger: "axis" },
              grid: { left: 56, right: 16, top: 18, bottom: 28 },
              xAxis: {
                type: "category",
                name: "Casualties",
                data: data.casualties_per_collision.map((c) => c.bucket),
              },
              yAxis: { type: "value" },
              series: [
                {
                  name: "Collisions",
                  type: "bar",
                  barMaxWidth: 36,
                  data: data.casualties_per_collision.map((c) => c.collisions),
                  itemStyle: { color: "#1D4ED8", borderRadius: [3, 3, 0, 0] },
                },
              ],
            }}
          />
        </ChartCard>
      </div>

      {/* Row 2: Histogram + Frequency Polygon AND Box Plot */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7">
          <ChartCard
            title="Casualty Age Histogram & Frequency Polygon"
            subtitle="5-year age bins (bars) overlaid with connected bin midpoints (frequency polygon)"
            grain="Casualty grain"
            interpretation="Casualty counts peak sharply in young-adult cohorts (ages 20–34) and taper steadily with age; -1 missing ages are excluded from distribution bins."
          >
            <EChart
              height={310}
              option={{
                tooltip: { trigger: "axis" },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 58, right: 20, top: 36, bottom: 38 },
                xAxis: {
                  type: "category",
                  name: "Age Bin (yrs)",
                  data: data.age_histogram.map((h) => h.bin_label),
                  axisLabel: { rotate: 35, fontSize: 10 },
                },
                yAxis: { type: "value", name: "Casualties" },
                series: [
                  {
                    name: "Histogram (Count)",
                    type: "bar",
                    barCategoryGap: "8%",
                    data: data.age_histogram.map((h) => h.count),
                    itemStyle: { color: "rgba(2, 132, 199, 0.38)", borderColor: "#0284C7", borderWidth: 1 },
                  },
                  {
                    name: "Frequency Polygon",
                    type: "line",
                    symbol: "circle",
                    symbolSize: 6,
                    data: data.age_histogram.map((h) => h.count),
                    itemStyle: { color: "#1D4ED8" },
                    lineStyle: { width: 2.2 },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-5">
          <ChartCard
            title="Casualty Age Spread by Severity (Box Plot)"
            subtitle="Min, Q1, Median, Q3, Max across Fatal, Serious, Slight"
            grain="Casualty grain"
            interpretation="Fatal casualties exhibit a visibly higher median age and upper quartile than slight casualties, reflecting increased physical vulnerability among older road users."
          >
            <EChart
              height={310}
              option={{
                tooltip: {
                  trigger: "item",
                  formatter: (p: unknown) => {
                    const item = p as { name: string; value: [number, number, number, number, number, number] };
                    const v = item.value;
                    return `${item.name}<br/>Max: ${v[5]} yrs<br/>Q3: ${v[4]} yrs<br/>Median: ${v[3]} yrs<br/>Q1: ${v[2]} yrs<br/>Min: ${v[1]} yrs`;
                  },
                },
                grid: { left: 52, right: 20, top: 24, bottom: 30 },
                xAxis: {
                  type: "category",
                  data: data.age_boxplot_by_severity.map((b) => b.category),
                },
                yAxis: { type: "value", name: "Age (years)", min: 0, max: 110 },
                series: [
                  {
                    name: "Age Distribution",
                    type: "boxplot",
                    data: data.age_boxplot_by_severity.map((b) => ({
                      value: [b.min, b.q1, b.median, b.q3, b.max],
                      itemStyle: {
                        color: "rgba(29, 78, 216, 0.14)",
                        borderColor: sevColor(b.category),
                        borderWidth: 2,
                      },
                    })),
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Row 3: Road User Type + Age Groups + Class/Sex */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6">
          <ChartCard
            title="Top Casualty Road-User Categories"
            subtitle="Stacked severity by mode of travel"
            grain="Casualty grain"
            interpretation="Car occupants account for the largest volume of casualties, while pedestrians, cyclists, and motorcyclists experience disproportionately higher serious/fatal shares."
          >
            <EChart
              height={320}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 155, right: 20, top: 32, bottom: 26 },
                xAxis: { type: "value" },
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.casualty_type.map((c) => c.label),
                  axisLabel: { fontSize: 10 },
                },
                series: [
                  {
                    name: "Fatal",
                    type: "bar",
                    stack: "ct",
                    data: data.casualty_type.map((c) => c.fatal),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                  },
                  {
                    name: "Serious",
                    type: "bar",
                    stack: "ct",
                    data: data.casualty_type.map((c) => c.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                  },
                  {
                    name: "Slight",
                    type: "bar",
                    stack: "ct",
                    data: data.casualty_type.map((c) => c.slight),
                    itemStyle: { color: SEVERITY_COLORS.Slight },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-6">
          <ChartCard
            title="Casualty Class & Sex Breakdown"
            subtitle="Driver/rider, passenger, and pedestrian severity profile"
            grain="Casualty grain"
            interpretation="Drivers/riders form the largest group by count, while pedestrians show elevated serious and fatal proportions."
          >
            <div className="space-y-4">
              <EChart
                height={185}
                option={{
                  tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                  legend: { top: 0, textStyle: { fontSize: 11 } },
                  grid: { left: 115, right: 20, top: 28, bottom: 20 },
                  xAxis: { type: "value" },
                  yAxis: {
                    type: "category",
                    inverse: true,
                    data: data.casualty_class.map((c) => c.label),
                    axisLabel: { fontSize: 11 },
                  },
                  series: [
                    { name: "Fatal", type: "bar", stack: "cc", data: data.casualty_class.map((c) => c.fatal), itemStyle: { color: SEVERITY_COLORS.Fatal } },
                    { name: "Serious", type: "bar", stack: "cc", data: data.casualty_class.map((c) => c.serious), itemStyle: { color: SEVERITY_COLORS.Serious } },
                    { name: "Slight", type: "bar", stack: "cc", data: data.casualty_class.map((c) => c.slight), itemStyle: { color: SEVERITY_COLORS.Slight } },
                  ],
                }}
              />
              <div className="overflow-x-auto border border-[var(--border-hairline)] rounded-md">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)]">
                    <tr>
                      <th className="px-3 py-1.5 font-semibold">Sex</th>
                      <th className="px-3 py-1.5 font-semibold text-right">Total</th>
                      <th className="px-3 py-1.5 font-semibold text-right">Fatal</th>
                      <th className="px-3 py-1.5 font-semibold text-right">Serious</th>
                      <th className="px-3 py-1.5 font-semibold text-right">Fatal Share</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-hairline)]">
                    {data.casualty_sex.map((s) => (
                      <tr key={s.label}>
                        <td className="px-3 py-1.5 font-medium">{s.label}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(s.total)}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums text-[#DC2626]">{formatNumber(s.fatal)}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(s.serious)}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums">
                          {s.total ? ((s.fatal / s.total) * 100).toFixed(2) : "0.00"}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </ChartCard>
        </div>
      </div>
    </div>
  );
}
