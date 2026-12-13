"use client";

import React, { useEffect } from "react";
import {
  CircleMarker,
  MapContainer,
  Popup,
  TileLayer,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { SEVERITY_COLORS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";

export interface GeoCluster {
  lat: number;
  lng: number;
  count: number;
  fatal: number;
  serious: number;
  slight: number;
}

export interface GeoMarker {
  collision_index: string;
  date: string;
  time: string;
  severity: number;
  severity_label: string;
  number_of_vehicles: number;
  number_of_casualties: number;
  lat: number;
  lng: number;
  police_force: string;
  region: string;
  weather: string;
  road_surface: string;
  speed_limit: number | null;
}

interface Props {
  clusters: GeoCluster[];
  markers: GeoMarker[];
  basemap: "esri" | "carto" | "osm";
  layerMode: "clusters" | "heatmap" | "markers";
  onViewportChange: (bounds: {
    min_lat: number;
    max_lat: number;
    min_lng: number;
    max_lng: number;
    zoom: number;
  }) => void;
}

function ViewportListener({
  onChange,
}: {
  onChange: Props["onViewportChange"];
}) {
  const map = useMapEvents({
    moveend: () => {
      const b = map.getBounds();
      onChange({
        min_lat: b.getSouth(),
        max_lat: b.getNorth(),
        min_lng: b.getWest(),
        max_lng: b.getEast(),
        zoom: map.getZoom(),
      });
    },
  });

  useEffect(() => {
    map.invalidateSize();
  }, [map]);

  return null;
}

const BASEMAPS = {
  esri: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Source: Esri, DeLorme, NAVTEQ",
  },
  carto: {
    url: "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
  },
  osm: {
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors",
  },
};

export default function LeafletMap({
  clusters,
  markers,
  basemap,
  layerMode,
  onViewportChange,
}: Props) {
  const bm = BASEMAPS[basemap];
  const maxCluster = Math.max(1, ...clusters.map((c) => c.count));

  return (
    <MapContainer
      center={[53.4, -1.8]}
      zoom={6}
      minZoom={5}
      maxZoom={17}
      style={{ height: "500px", width: "100%", borderRadius: "0.5rem" }}
    >
      <TileLayer url={bm.url} attribution={bm.attribution} />
      <ViewportListener onChange={onViewportChange} />

      {layerMode === "clusters" &&
        clusters.map((c, idx) => {
          const r = Math.max(5, Math.min(26, 4 + Math.sqrt(c.count / maxCluster) * 22));
          const hasFatal = c.fatal > 0;
          return (
            <CircleMarker
              key={`cl-${idx}`}
              center={[c.lat, c.lng]}
              radius={r}
              pathOptions={{
                color: hasFatal ? "#DC2626" : "#1D4ED8",
                fillColor: hasFatal ? "#DC2626" : "#1D4ED8",
                fillOpacity: 0.42,
                weight: 1.5,
              }}
            >
              <Popup>
                <div className="text-xs space-y-1">
                  <div className="font-semibold">Spatial Cluster Cell</div>
                  <div>Collisions: <strong>{formatNumber(c.count)}</strong></div>
                  <div className="text-red-600">Fatal: {formatNumber(c.fatal)}</div>
                  <div className="text-amber-700">Serious: {formatNumber(c.serious)}</div>
                  <div className="text-sky-700">Slight: {formatNumber(c.slight)}</div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

      {layerMode === "heatmap" &&
        clusters.map((c, idx) => {
          const ratio = c.count / maxCluster;
          const color =
            ratio > 0.55 ? "#DC2626" : ratio > 0.25 ? "#D97706" : "#0284C7";
          return (
            <CircleMarker
              key={`hm-${idx}`}
              center={[c.lat, c.lng]}
              radius={10 + ratio * 24}
              pathOptions={{
                stroke: false,
                fillColor: color,
                fillOpacity: Math.min(0.65, 0.18 + ratio * 0.55),
              }}
            >
              <Popup>
                <div className="text-xs">
                  <strong>Hotspot Density:</strong> {formatNumber(c.count)} collisions ({c.fatal} fatal)
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

      {layerMode === "markers" &&
        markers.map((m) => {
          const color =
            SEVERITY_COLORS[m.severity_label as keyof typeof SEVERITY_COLORS] ||
            "#0284C7";
          return (
            <CircleMarker
              key={m.collision_index}
              center={[m.lat, m.lng]}
              radius={m.severity === 1 ? 6 : 4.5}
              pathOptions={{
                color,
                fillColor: color,
                fillOpacity: 0.8,
                weight: 1,
              }}
            >
              <Popup>
                <div className="text-xs space-y-1 min-w-[190px]">
                  <div className="font-semibold border-b pb-1">
                    Collision {m.collision_index}
                  </div>
                  <div>
                    <strong>Severity:</strong> {m.severity_label}
                  </div>
                  <div>
                    <strong>Date / Time:</strong> {m.date} {m.time}
                  </div>
                  <div>
                    <strong>Impact:</strong> {m.number_of_vehicles} vehicle(s),{" "}
                    {m.number_of_casualties} casualty(s)
                  </div>
                  <div>
                    <strong>Police Force:</strong> {m.police_force} ({m.region})
                  </div>
                  <div>
                    <strong>Conditions:</strong> {m.weather} · {m.road_surface}
                  </div>
                  <div>
                    <strong>Speed Limit:</strong>{" "}
                    {m.speed_limit ? `${m.speed_limit} mph` : "Unknown"}
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
    </MapContainer>
  );
}
