"use client";

import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import { useAnalytics } from "@/components/layout/AnalyticsContext";

interface EChartProps {
  option: echarts.EChartsOption;
  height?: number;
  className?: string;
}

export function EChart({ option, height = 320, className = "" }: EChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);
  const { theme } = useAnalytics();

  useEffect(() => {
    if (!containerRef.current) return;
    if (instanceRef.current) {
      instanceRef.current.dispose();
    }
    const chart = echarts.init(containerRef.current, theme === "dark" ? "dark" : undefined);
    instanceRef.current = chart;

    const ro = new ResizeObserver(() => {
      chart.resize();
    });
    ro.observe(containerRef.current);

    return () => {
      ro.disconnect();
      chart.dispose();
      instanceRef.current = null;
    };
  }, [theme]);

  useEffect(() => {
    if (!instanceRef.current) return;
    const baseOption: echarts.EChartsOption = {
      backgroundColor: "transparent",
      textStyle: {
        fontFamily: "var(--font-sans), system-ui, sans-serif",
      },
      ...option,
    };
    instanceRef.current.setOption(baseOption, { notMerge: true });
  }, [option, theme]);

  return (
    <div
      ref={containerRef}
      style={{ height: `${height}px`, width: "100%" }}
      className={className}
    />
  );
}
