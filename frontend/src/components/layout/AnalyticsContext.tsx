"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import type { DataStatusResponse, GlobalFilters } from "@/types/analytics";

interface AnalyticsContextValue {
  filters: GlobalFilters;
  setFilter: <K extends keyof GlobalFilters>(key: K, value: GlobalFilters[K]) => void;
  resetFilters: () => void;
  status: DataStatusResponse | null;
  refreshStatus: () => Promise<void>;
  theme: "light" | "dark";
  toggleTheme: () => void;
}

const AnalyticsContext = createContext<AnalyticsContextValue | null>(null);

export function AnalyticsProvider({ children }: { children: React.ReactNode }) {
  const [filters, setFilters] = useState<GlobalFilters>({});
  const [status, setStatus] = useState<DataStatusResponse | null>(null);
  const [theme, setTheme] = useState<"light" | "dark">("light");

  const refreshStatus = useCallback(async () => {
    try {
      const data = await apiGet<DataStatusResponse>("/api/data/status");
      setStatus(data);
    } catch {
      // Backend might be starting up
    }
  }, []);

  useEffect(() => {
    refreshStatus();
  }, [refreshStatus]);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [theme]);

  const setFilter = useCallback(
    <K extends keyof GlobalFilters>(key: K, value: GlobalFilters[K]) => {
      setFilters((prev) => {
        const next = { ...prev };
        if (value === undefined || value === "" || value === null) {
          delete next[key];
        } else {
          next[key] = value;
        }
        return next;
      });
    },
    []
  );

  const resetFilters = useCallback(() => setFilters({}), []);
  const toggleTheme = useCallback(
    () => setTheme((t) => (t === "light" ? "dark" : "light")),
    []
  );

  return (
    <AnalyticsContext.Provider
      value={{ filters, setFilter, resetFilters, status, refreshStatus, theme, toggleTheme }}
    >
      {children}
    </AnalyticsContext.Provider>
  );
}

export function useAnalytics() {
  const ctx = useContext(AnalyticsContext);
  if (!ctx) throw new Error("useAnalytics must be used inside AnalyticsProvider");
  return ctx;
}
