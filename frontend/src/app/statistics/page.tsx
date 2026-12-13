"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Info } from "lucide-react";
import { apiGet } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Badge, Card, ErrorPanel, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";

interface StatsResponse {
  empty: boolean;
  grain: string;
  descriptive: Array<{
    variable: string;
    unit: string;
    grain: string;
    n: number;
    mean: number;
    median: number;
    mode: number;
    std: number;
    variance: number;
    q1: number;
    q3: number;
    iqr: number;
    min: number;
    max: number;
    skewness: number;
    iqr_outlier_count: number;
    iqr_outlier_pct: number;
  }>;
  correlation: {
    labels: string[];
    pearson_cells: Array<[number, number, number]>;
    spearman_cells: Array<[number, number, number]>;
    note: string;
  };
  scatter_pairs: Record<
    string,
    {
      x_label: string;
      y_label: string;
      n: number;
      pearson_r: number;
      pearson_p: number;
      spearman_rho: number;
      trendline: Array<[number, number]>;
      points: Array<[number, number, string]>;
    }
  >;
  chi_square: Array<{
    test: string;
    valid: boolean;
    n?: number;
    chi2_statistic?: number;
    degrees_of_freedom?: number;
    p_value_display?: string;
    cramers_v?: number;
    effect_strength?: string;
    min_expected_freq?: number;
    cells_below_5_expected?: string;
    null_hypothesis?: string;
    alternative_hypothesis?: string;
    interpretation?: string;
    reason?: string;
  }>;
}

export default function StatisticsPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<StatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [corrMethod, setCorrMethod] = useState<"pearson" | "spearman">("pearson");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<StatsResponse>("/api/analytics/statistics", filters);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to compute statistical analysis.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingPanel message="Running SciPy descriptive, correlation & Chi-square tests..." />;
  if (error || !data) return <ErrorPanel error={error || "No statistical results."} onRetry={loadData} />;
  if (data.empty) return <ErrorPanel error="No records match the current filters." />;

  const corrCells =
    corrMethod === "pearson" ? data.correlation.pearson_cells : data.correlation.spearman_cells;
  const driverVehicleScatter = data.scatter_pairs?.driver_vs_vehicle_age;
  const speedCasScatter = data.scatter_pairs?.speed_vs_casualties;

  return (
    <div className="space-y-6">
      <Card className="p-4 flex items-start gap-3 bg-[var(--accent-soft)]/50">
        <Info className="h-4 w-4 text-[var(--accent-primary)] shrink-0 mt-0.5" />
        <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
          <span className="font-semibold text-[var(--ink-primary)]">
            Statistical Rigor & Non-Causation:
          </span>{" "}
          {data.correlation.note} Statistical significance (<em>p</em> &lt; 0.05) identifies association in observational STATS19 records and does not prove causal effect.
        </p>
      </Card>

      {/* Descriptive Statistics + Outlier Summary Table */}
      <Card className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold">
              Descriptive Statistics & IQR Outlier Summary
            </h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Estimates of location, dispersion, skewness, and Tukey IQR outlier flags (retained in dataset as genuine events).
            </p>
          </div>
          <Badge tone="accent">Multi-grain verified</Badge>
        </div>

        <div className="overflow-x-auto border border-[var(--border-hairline)] rounded-md">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)]">
              <tr>
                <th className="px-3 py-2 font-semibold">Variable</th>
                <th className="px-3 py-2 font-semibold">Grain</th>
                <th className="px-3 py-2 font-semibold text-right">N</th>
                <th className="px-3 py-2 font-semibold text-right">Mean</th>
                <th className="px-3 py-2 font-semibold text-right">Median</th>
                <th className="px-3 py-2 font-semibold text-right">Mode</th>
                <th className="px-3 py-2 font-semibold text-right">Std Dev</th>
                <th className="px-3 py-2 font-semibold text-right">Variance</th>
                <th className="px-3 py-2 font-semibold text-right">IQR (Q1–Q3)</th>
                <th className="px-3 py-2 font-semibold text-right">Min / Max</th>
                <th className="px-3 py-2 font-semibold text-right">Skew</th>
                <th className="px-3 py-2 font-semibold text-right">IQR Outliers</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {data.descriptive.map((d) => (
                <tr key={d.variable}>
                  <td className="px-3 py-2 font-medium">{d.variable}</td>
                  <td className="px-3 py-2 text-[var(--ink-muted)]">{d.grain}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{formatNumber(d.n)}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.mean}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.median}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.mode}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.std}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.variance}</td>
                  <td className="px-3 py-2 text-right tabular-nums">
                    {d.iqr} ({d.q1}–{d.q3})
                  </td>
                  <td className="px-3 py-2 text-right tabular-nums">
                    {d.min} / {d.max}
                  </td>
                  <td className="px-3 py-2 text-right tabular-nums">{d.skewness}</td>
                  <td className="px-3 py-2 text-right tabular-nums">
                    {formatNumber(d.iqr_outlier_count)} ({d.iqr_outlier_pct}%)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Correlation Heatmap + Scatter Plots */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6">
          <ChartCard
            title={`Collision-Grain ${corrMethod === "pearson" ? "Pearson r" : "Spearman ρ"} Correlation Heatmap`}
            subtitle="Linear and monotonic relationships among continuous & count variables"
            grain="Collision + 1:1 Agg Grain"
            rightSlot={
              <div className="flex rounded-md border border-[var(--border-hairline)] overflow-hidden text-xs">
                {(["pearson", "spearman"] as const).map((m) => (
                  <button
                    key={m}
                    onClick={() => setCorrMethod(m)}
                    className={`px-2.5 py-1 capitalize ${
                      corrMethod === m
                        ? "bg-[var(--accent-primary)] text-white font-medium"
                        : "bg-[var(--bg-surface)] text-[var(--ink-secondary)]"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            }
            interpretation="Correlation coefficients among numeric road-safety attributes are generally modest in magnitude, highlighting that crash outcomes depend heavily on categorical environmental and road-user context tested below."
          >
            <EChart
              height={340}
              option={{
                tooltip: {
                  position: "top",
                  formatter: (p: unknown) => {
                    const item = p as { value: [number, number, number] };
                    const lbls = data.correlation.labels;
                    return `${lbls[item.value[1]]} vs ${lbls[item.value[0]]}<br/>r = ${item.value[2]}`;
                  },
                },
                grid: { left: 135, right: 20, top: 12, bottom: 86 },
                xAxis: {
                  type: "category",
                  data: data.correlation.labels,
                  axisLabel: { rotate: 35, fontSize: 10 },
                },
                yAxis: {
                  type: "category",
                  inverse: true,
                  data: data.correlation.labels,
                  axisLabel: { fontSize: 10 },
                },
                visualMap: {
                  min: -1,
                  max: 1,
                  orient: "horizontal",
                  left: "center",
                  bottom: 0,
                  itemWidth: 12,
                  itemHeight: 150,
                  inRange: { color: ["#DC2626", "#F8FAFC", "#1D4ED8"] },
                },
                series: [
                  {
                    type: "heatmap",
                    data: corrCells,
                    label: { show: true, fontSize: 10 },
                  },
                ],
              }}
            />
          </ChartCard>
        </div>

        <div className="lg:col-span-6 space-y-4">
          {driverVehicleScatter && (
            <ChartCard
              title="Scatter Plot: Mean Driver Age vs. Mean Vehicle Age"
              subtitle={`N = ${formatNumber(driverVehicleScatter.n)} · Pearson r = ${driverVehicleScatter.pearson_r} · Spearman ρ = ${driverVehicleScatter.spearman_rho}`}
              grain="Collision 1:1 Agg (1,200 sample + full OLS line)"
              interpretation="OLS trendline fitted across all valid filtered collisions shows how driver age relates only weakly to vehicle fleet age."
            >
              <EChart
                height={250}
                option={{
                  tooltip: { trigger: "item" },
                  grid: { left: 50, right: 20, top: 18, bottom: 32 },
                  xAxis: { type: "value", name: "Driver Age", min: 15, max: 95 },
                  yAxis: { type: "value", name: "Vehicle Age", min: 0, max: 35 },
                  series: [
                    {
                      name: "Collisions",
                      type: "scatter",
                      symbolSize: 5,
                      data: driverVehicleScatter.points.map((pt) => ({
                        value: [pt[0], pt[1]],
                        itemStyle: {
                          color:
                            SEVERITY_COLORS[pt[2] as keyof typeof SEVERITY_COLORS] ||
                            "#0284C7",
                          opacity: 0.45,
                        },
                      })),
                    },
                    {
                      name: "OLS Trend",
                      type: "line",
                      showSymbol: false,
                      data: driverVehicleScatter.trendline,
                      lineStyle: { color: "#0F172A", width: 2, type: "dashed" },
                    },
                  ],
                }}
              />
            </ChartCard>
          )}

          {speedCasScatter && (
            <ChartCard
              title="Scatter Plot: Speed Limit vs. Casualties per Collision"
              subtitle={`N = ${formatNumber(speedCasScatter.n)} · Pearson r = ${speedCasScatter.pearson_r} · Spearman ρ = ${speedCasScatter.spearman_rho}`}
              grain="Collision 1:1 Agg"
            >
              <EChart
                height={210}
                option={{
                  tooltip: { trigger: "item" },
                  grid: { left: 50, right: 20, top: 16, bottom: 30 },
                  xAxis: { type: "value", name: "Speed (mph)", min: 15, max: 75 },
                  yAxis: { type: "value", name: "Casualties", min: 0 },
                  series: [
                    {
                      type: "scatter",
                      symbolSize: 5,
                      data: speedCasScatter.points.map((pt) => ({
                        value: [pt[0], pt[1]],
                        itemStyle: {
                          color:
                            SEVERITY_COLORS[pt[2] as keyof typeof SEVERITY_COLORS] ||
                            "#0284C7",
                          opacity: 0.45,
                        },
                      })),
                    },
                    {
                      type: "line",
                      showSymbol: false,
                      data: speedCasScatter.trendline,
                      lineStyle: { color: "#0F172A", width: 2, type: "dashed" },
                    },
                  ],
                }}
              />
            </ChartCard>
          )}
        </div>
      </div>

      {/* Chi-Square Association Tests */}
      <Card className="p-5 space-y-3">
        <div>
          <h2 className="text-sm font-semibold">
            Chi-Square Tests of Independence & Cramér&apos;s V Effect Sizes
          </h2>
          <p className="text-xs text-[var(--ink-muted)]">
            Evaluating categorical associations against collision severity at unique collision grain.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {data.chi_square.map((t) => (
            <div
              key={t.test}
              className="rounded-md border border-[var(--border-hairline)] p-4 space-y-2"
            >
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-xs font-semibold text-[var(--ink-primary)]">{t.test}</h3>
                {t.valid && (
                  <Badge tone={t.effect_strength === "Negligible" ? "neutral" : "accent"}>
                    V = {t.cramers_v} ({t.effect_strength})
                  </Badge>
                )}
              </div>
              {t.valid ? (
                <>
                  <div className="grid grid-cols-4 gap-2 text-[11px] bg-[var(--bg-subtle)] rounded p-2">
                    <div>
                      <div className="text-[var(--ink-muted)]">Chi²</div>
                      <div className="font-semibold tabular-nums">{formatNumber(t.chi2_statistic)}</div>
                    </div>
                    <div>
                      <div className="text-[var(--ink-muted)]">df</div>
                      <div className="font-semibold tabular-nums">{t.degrees_of_freedom}</div>
                    </div>
                    <div>
                      <div className="text-[var(--ink-muted)]">p-value</div>
                      <div className="font-semibold tabular-nums">{t.p_value_display}</div>
                    </div>
                    <div>
                      <div className="text-[var(--ink-muted)]">Cells &lt; 5 Exp</div>
                      <div className="font-semibold tabular-nums">{t.cells_below_5_expected}</div>
                    </div>
                  </div>
                  <div className="text-[11px] text-[var(--ink-muted)] space-y-0.5">
                    <div><strong>H₀:</strong> {t.null_hypothesis}</div>
                    <div><strong>H₁:</strong> {t.alternative_hypothesis}</div>
                  </div>
                  <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
                    {t.interpretation}
                  </p>
                </>
              ) : (
                <p className="text-xs text-[var(--ink-muted)]">{t.reason}</p>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
