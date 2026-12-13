"use client";

import React, { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { apiGet } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { useAnalytics } from "@/components/layout/AnalyticsContext";
import { Badge, Card, ErrorPanel, KpiCard, LoadingPanel } from "@/components/ui/primitives";
import { ChartCard } from "@/components/charts/ChartCard";
import { EChart } from "@/components/charts/EChart";
import type { GeoCluster, GeoMarker } from "@/components/charts/LeafletMap";

const LeafletMap = dynamic(() => import("@/components/charts/LeafletMap"), {
  ssr: false,
  loading: () => (
    <div className="h-[500px] flex items-center justify-center rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] text-xs text-[var(--ink-muted)]">
      Initializing interactive Leaflet map...
    </div>
  ),
});

interface GeoResponse {
  coordinate_summary: {
    total_filtered: number;
    valid_mapped: number;
    excluded_invalid_coords: number;
  };
  regions: Array<{ region: string; collisions: number; fatal: number; serious: number; fatal_pct: number }>;
  top_police_forces: Array<{ police_force: string; region: string; collisions: number; fatal: number; serious: number }>;
  top_local_authorities: Array<{ la_ons_code: string; police_force: string; collisions: number; fatal: number }>;
  clusters: GeoCluster[];
  markers: GeoMarker[];
}

export default function GeographyPage() {
  const { filters } = useAnalytics();
  const [data, setData] = useState<GeoResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [basemap, setBasemap] = useState<"esri" | "carto" | "osm">("esri");
  const [layerMode, setLayerMode] = useState<"clusters" | "heatmap" | "markers">("clusters");
  const [viewport, setViewport] = useState<{
    min_lat?: number;
    max_lat?: number;
    min_lng?: number;
    max_lng?: number;
    zoom: number;
  }>({ zoom: 6 });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiGet<GeoResponse>("/api/analytics/geographic", filters, {
        min_lat: viewport.min_lat,
        max_lat: viewport.max_lat,
        min_lng: viewport.min_lng,
        max_lng: viewport.max_lng,
        zoom: viewport.zoom,
        limit: 600,
      });
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load geographic intelligence.");
    } finally {
      setLoading(false);
    }
  }, [filters, viewport]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return (
    <div className="space-y-6">
      {data && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <KpiCard
            label="Filtered Collisions"
            value={formatNumber(data.coordinate_summary.total_filtered)}
            tone="accent"
          />
          <KpiCard
            label="Valid WGS84 Mapped"
            value={formatNumber(data.coordinate_summary.valid_mapped)}
            subtext="Inside GB bounds"
            tone="slight"
          />
          <KpiCard
            label="Excluded Invalid / Null Coords"
            value={formatNumber(data.coordinate_summary.excluded_invalid_coords)}
            subtext="Omitted from map layers"
            tone="neutral"
          />
          <KpiCard
            label="Active Viewport Clusters / Sample"
            value={`${formatNumber(data.clusters.length)} / ${formatNumber(data.markers.length)}`}
            subtext={`Zoom level ${viewport.zoom}`}
            tone="accent"
          />
        </div>
      )}

      {error && <ErrorPanel error={error} onRetry={loadData} />}

      {/* Interactive Map Card */}
      <Card className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold">
              Great Britain Collision Map (Viewport-Bounded)
            </h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Pan or zoom to recompute clusters and bounded collision markers (max 600 markers per viewport).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div className="flex rounded-md border border-[var(--border-hairline)] overflow-hidden">
              {(
                [
                  ["clusters", "Clusters"],
                  ["heatmap", "Heatmap"],
                  ["markers", "Individual Markers"],
                ] as const
              ).map(([mode, lbl]) => (
                <button
                  key={mode}
                  onClick={() => setLayerMode(mode)}
                  className={`px-2.5 py-1 ${
                    layerMode === mode
                      ? "bg-[var(--accent-primary)] text-white font-medium"
                      : "bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>

            <select
              aria-label="Basemap provider"
              value={basemap}
              onChange={(e) => setBasemap(e.target.value as "esri" | "carto" | "osm")}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1 text-xs"
            >
              <option value="esri">Esri World Street Map</option>
              <option value="carto">CartoDB Light (Positron)</option>
              <option value="osm">OpenStreetMap</option>
            </select>

            <Badge tone="accent">Collision grain</Badge>
          </div>
        </div>

        {loading && !data ? (
          <LoadingPanel message="Loading spatial clusters..." />
        ) : (
          <LeafletMap
            clusters={data?.clusters || []}
            markers={data?.markers || []}
            basemap={basemap}
            layerMode={layerMode}
            onViewportChange={(b) => setViewport(b)}
          />
        )}
      </Card>

      {data && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-6">
            <ChartCard
              title="Regional Collision Volume & Fatal Rate"
              subtitle="Great Britain police-force regions"
              grain="Collision grain"
              interpretation="London leads absolute collision counts while rural regions such as Scotland, Wales, and the South West exhibit higher fatal collision percentages due to higher-speed rural roads."
            >
              <EChart
                height={320}
                option={{
                  tooltip: { trigger: "axis" },
                  legend: { top: 0, textStyle: { fontSize: 11 } },
                  grid: { left: 150, right: 50, top: 34, bottom: 26 },
                  xAxis: [
                    { type: "value", name: "Collisions" },
                    { type: "value", name: "Fatal %", axisLabel: { formatter: "{value}%" } },
                  ],
                  yAxis: {
                    type: "category",
                    inverse: true,
                    data: data.regions.map((r) => r.region),
                    axisLabel: { fontSize: 10 },
                  },
                  series: [
                    {
                      name: "Collisions",
                      type: "bar",
                      data: data.regions.map((r) => r.collisions),
                      itemStyle: { color: "#1D4ED8" },
                    },
                    {
                      name: "Fatal %",
                      type: "line",
                      xAxisIndex: 1,
                      symbolSize: 7,
                      data: data.regions.map((r) => r.fatal_pct),
                      itemStyle: { color: "#DC2626" },
                    },
                  ],
                }}
              />
            </ChartCard>
          </div>

          <div className="lg:col-span-6">
            <ChartCard
              title="Top Police Forces & ONS Local Authority Codes"
              subtitle="Highest collision jurisdictions in active selection"
              grain="Collision grain"
            >
              <div className="overflow-x-auto max-h-80 border border-[var(--border-hairline)] rounded-md">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--bg-subtle)] text-[var(--ink-secondary)] sticky top-0">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Police Force</th>
                      <th className="px-3 py-2 font-semibold">Region</th>
                      <th className="px-3 py-2 font-semibold text-right">Collisions</th>
                      <th className="px-3 py-2 font-semibold text-right">Fatal</th>
                      <th className="px-3 py-2 font-semibold text-right">Serious</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-hairline)]">
                    {data.top_police_forces.map((pf) => (
                      <tr key={pf.police_force}>
                        <td className="px-3 py-1.5 font-medium">{pf.police_force}</td>
                        <td className="px-3 py-1.5 text-[var(--ink-muted)]">{pf.region}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(pf.collisions)}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums text-[#DC2626]">{formatNumber(pf.fatal)}</td>
                        <td className="px-3 py-1.5 text-right tabular-nums">{formatNumber(pf.serious)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </ChartCard>
          </div>
        </div>
      )}
    </div>
  );
}
