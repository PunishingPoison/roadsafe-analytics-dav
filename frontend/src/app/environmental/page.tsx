"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { apiGet } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";

interface ConditionRow {
  label: string;
  total: number;
  fatal: number;
  serious: number;
  slight: number;
  fatal_pct: number;
  ksi_pct?: number;
}

interface EnvResponse {
  weather: ConditionRow[];
  road_surface: ConditionRow[];
  lighting: ConditionRow[];
  road_type: ConditionRow[];
  speed_limit: ConditionRow[];
  junction: ConditionRow[];
  vehicle_type: ConditionRow[];
  vehicle_manoeuvre: Array<{ label: string; total: number; fatal: number; fatal_pct: number }>;
  vehicle_age_histogram: Array<{ bin_label: string; count: number }>;
  vehicle_age_boxplot: Array<{
    category: string;
    min: number;
    q1: number;
    median: number;
    q3: number;
    max: number;
    n: number;
  }>;
  weather_surface_crosstab: Array<{ weather: string; road_surface: string; count: number }>;
}

export default function EnvironmentalPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<EnvResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<EnvResponse>("/api/analytics/environment", filters);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load environmental & vehicle analysis.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingPanel message="Analyzing environmental & vehicle factors..." />;
  if (error || !data) return <ErrorPanel error={error || "No data."} onRetry={loadData} />;

  const wxCats = Array.from(new Set(data.weather_surface_crosstab.map((x) => x.weather)));
  const surfCats = Array.from(new Set(data.weather_surface_crosstab.map((x) => x.road_surface)));
  const wxCells = data.weather_surface_crosstab.map((x) => [
    surfCats.indexOf(x.road_surface),
    wxCats.indexOf(x.weather),
    x.count,
  ]);
  const maxWx = Math.max(1, ...data.weather_surface_crosstab.map((x) => x.count));

  return (
    <div className="space-y-6">
      <Card className="p-4 flex items-start gap-3 bg-amber-50/60 dark:bg-amber-950/20 border-amber-200 dark:border-amber-900">
        <AlertTriangle className="h-4 w-4 text-[#D97706] shrink-0 mt-0.5" />
        <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
          <span className="font-semibold text-[var(--ink-primary)]">
            Frequency vs. Per-Mile Risk:
          </span>{" "}
          High collision volume in fine weather or 30 mph zones reflects traffic exposure (more vehicle-miles driven), not lower danger elsewhere. Examine{" "}
          <strong>Fatal %</strong> and <strong>KSI %</strong> alongside raw counts to identify conditions where crashes become more severe (e.g., high-speed rural carriageways and unlit darkness).
        </p>
      </Card>

      {/* Row 1: Speed Limit Count + Fatal % AND Road Type */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7">
          <ChartCard
            title="Collisions & Fatal Share by Posted Speed Limit"
            subtitle="Bars show collision frequency; line shows fatal collision percentage"
            grain="Collision grain"
            interpretation="While 30 mph urban roads carry the highest crash count, fatal collision share climbs sharply on 60 mph and 70 mph roads."
          >
            <EChart
              height={300}
              option={{
                tooltip: { trigger: "axis" },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 58, right: 54, top: 36, bottom: 28 },
                xAxis: { type: "category", data: data.speed_limit.map((s) => s.label) },
                yAxis: [
                  { type: "value", name: "Collisions" },
                  { type: "value", name: "Fatal %", axisLabel: { formatter: "{value}%" } },
                ],
                series: [
                  {
                    name: "Collisions",
                    type: "bar",
                    barMaxWidth: 36,
                    data: data.speed_limit.map((s) => s.total),
                    itemStyle: { color: "#0284C7", borderRadius: [3, 3, 0, 0] },
                  },
                  {
                    name: "Fatal %",
                    type: "line",
                    yAxisIndex: 1,
                    symbolSize: 8,
                    data: data.speed_limit.map((s) => s.fatal_pct),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                    lineStyle: { width: 2.5 },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-5">
          <ChartCard
            title="Lighting Conditions & Severity"
            subtitle="Collision volume and fatal percentage across lighting states"
            grain="Collision grain"
            interpretation="Darkness without street lighting has a substantially higher fatal collision percentage than daylight or lit urban streets."
          >
            <EChart
              height={300}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                legend: { top: 0, textStyle: { fontSize: 11 } },
                grid: { left: 145, right: 50, top: 34, bottom: 26 },
                xAxis: [
                  { type: "value", name: "Collisions" },
                ],
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.lighting.map((l) => l.label),
                  axisLabel: { fontSize: 10 },
                },
                series: [
                  {
                    name: "Fatal",
                    type: "bar",
                    stack: "lt",
                    data: data.lighting.map((l) => l.fatal),
                    itemStyle: { color: SEVERITY_COLORS.Fatal },
                  },
                  {
                    name: "Serious",
                    type: "bar",
                    stack: "lt",
                    data: data.lighting.map((l) => l.serious),
                    itemStyle: { color: SEVERITY_COLORS.Serious },
                  },
                  {
                    name: "Slight",
                    type: "bar",
                    stack: "lt",
                    data: data.lighting.map((l) => l.slight),
                    itemStyle: { color: SEVERITY_COLORS.Slight },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>
      </div>

      {/* Row 2: Weather x Road Surface Heatmap + Road Type/Junction */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7">
          <ChartCard
            title="Weather × Road Surface Interaction Heatmap"
            subtitle="Joint occurrence frequency across weather and surface states"
            grain="Collision grain"
            interpretation="Fine weather on dry roads and rain on wet/damp surfaces account for the overwhelming majority of incidents."
          >
            <EChart
              height={290}
              option={{
                tooltip: {
                  position: "top",
                  formatter: (p: unknown) => {
                    const item = p as { value: [number, number, number] };
                    return `${wxCats[item.value[1]]} + ${surfCats[item.value[0]]}<br/>Collisions: ${formatNumber(item.value[2])}`;
                  },
                },
                grid: { left: 155, right: 20, top: 14, bottom: 48 },
                xAxis: { type: "category", data: surfCats, axisLabel: { fontSize: 10 } },
                yAxis: { type: "category", inverse: true, data: wxCats, axisLabel: { fontSize: 10 } },
                visualMap: {
                  min: 0,
                  max: maxWx,
                  orient: "horizontal",
                  left: "center",
                  bottom: 0,
                  itemWidth: 12,
                  itemHeight: 130,
                  inRange: { color: ["#EFF6FF", "#60A5FA", "#1D4ED8"] },
                },
                series: [{ type: "heatmap", data: wxCells, label: { show: true, fontSize: 10 } }],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-5">
          <ChartCard
            title="Road Type & Junction Profile"
            subtitle="Top road geometries by collision volume and fatal rate"
            grain="Collision grain"
          >
            <div className="overflow-x-auto max-h-72 border border-[var(--border-hairline)] rounded-md">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)] sticky top-0">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Road / Junction</th>
                    <th className="px-3 py-2 font-semibold text-right">Collisions</th>
                    <th className="px-3 py-2 font-semibold text-right">Fatal %</th>
                    <th className="px-3 py-2 font-semibold text-right">KSI %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)]">
                  {data.road_type.map((r) => (
                    <tr key={`rt-${r.label}`}>
                      <td className="px-3 py-1.5 font-medium">{r.label}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(r.total)}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums text-[#DC2626]">{r.fatal_pct.toFixed(2)}%</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{(r.ksi_pct ?? 0).toFixed(1)}%</td>
                    </tr>
                  ))}
                  {data.junction.slice(0, 6).map((j) => (
                    <tr key={`jn-${j.label}`} className="bg-[var(--bg-subtle)]/40">
                      <td className="px-3 py-1.5 text-[var(--ink-secondary)]">Junction: {j.label}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(j.total)}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums text-[#DC2626]">{j.fatal_pct.toFixed(2)}%</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{(j.ksi_pct ?? 0).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </ChartCard>
        </div>
      </div>

      {/* Row 3: Vehicle Analysis (Vehicle Grain!) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6">
          <ChartCard
            title="Vehicle Categories Involved"
            subtitle="Count of vehicles involved and fatal-collision involvement share"
            grain="Vehicle grain"
            interpretation="Passenger cars dominate vehicle counts, whereas heavy goods vehicles (HGVs) and high-capacity motorcycles exhibit the highest fatal collision involvement percentages."
          >
            <EChart
              height={320}
              option={{
                tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
                grid: { left: 155, right: 20, top: 14, bottom: 26 },
                xAxis: { type: "value" },
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.vehicle_type.map((v) => v.label),
                  axisLabel: { fontSize: 10 },
                },
                series: [
                  {
                    name: "Vehicles Involved",
                    type: "bar",
                    data: data.vehicle_type.map((v) => v.total),
                    itemStyle: { color: "#1D4ED8", borderRadius: [0, 3, 3, 0] },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-6">
          <ChartCard
            title="Vehicle Age Distribution & Box Plot"
            subtitle="Cleaned vehicle age (0–30 yrs histogram) & spread by severity"
            grain="Vehicle grain"
            interpretation="Vehicle fleet age centers around 8–10 years; corrupted year-as-age entries (>125) and -1 sentinels are excluded cleanly."
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <EChart
                height={290}
                option={{
                  tooltip: { trigger: "axis" },
                  grid: { left: 50, right: 12, top: 18, bottom: 38 },
                  xAxis: {
                    type: "category",
                    data: data.vehicle_age_histogram.map((h) => h.bin_label),
                    axisLabel: { rotate: 40, fontSize: 9 },
                  },
                  yAxis: { type: "value" },
                  series: [
                    {
                      name: "Vehicles",
                      type: "bar",
                      data: data.vehicle_age_histogram.map((h) => h.count),
                      itemStyle: { color: "#0D9488" },
                    },
                  ],
                }}
              />
              <EChart
                height={290}
                option={{
                  tooltip: { trigger: "item" },
                  grid: { left: 42, right: 12, top: 18, bottom: 28 },
                  xAxis: {
                    type: "category",
                    data: data.vehicle_age_boxplot.map((b) => b.category),
                  },
                  yAxis: { type: "value", name: "Yrs", max: 40 },
                  series: [
                    {
                      type: "boxplot",
                      data: data.vehicle_age_boxplot.map((b) => [
                        b.min,
                        b.q1,
                        b.median,
                        b.q3,
                        Math.min(40, b.max),
                      ]),
                      itemStyle: { borderColor: "#1D4ED8" },
                    },
                  ],
                }}
              />
            </div>
          </ChartCard>
        </div>
      </div>
    </div>
  );
}
