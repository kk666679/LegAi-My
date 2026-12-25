"use client";

import * as React from "react";

export type ThemeMode = "light" | "dark" | "system";
export type DashboardLayout = "grid" | "list" | "compact" | "comfortable" | "analytics";
export type NavMode = "expanded" | "collapsed" | "icon";
export type WorkspaceKind = "personal" | "law-firm" | "corporate-legal" | "compliance" | "admin";
export type DateRangePreset = "today" | "7d" | "30d" | "90d" | "quarter" | "year" | "custom";
export type ChartMode = "bar" | "line" | "area" | "donut" | "table";
export type Jurisdiction = "MY" | "SG" | "UK" | "EU" | "ASEAN";

export interface WorkspacePreferences {
  layout: DashboardLayout;
  navMode: NavMode;
  workspace: WorkspaceKind;
  jurisdiction: Jurisdiction;
  dateRange: DateRangePreset;
  chartMode: ChartMode;
  showKpis: boolean;
  showAnalytics: boolean;
  showAlerts: boolean;
  showAgents: boolean;
  showMatters: boolean;
  showDocuments: boolean;
  compactCards: boolean;
}

export const DEFAULT_PREFERENCES: WorkspacePreferences = {
  layout: "grid",
  navMode: "expanded",
  workspace: "law-firm",
  jurisdiction: "MY",
  dateRange: "30d",
  chartMode: "bar",
  showKpis: true,
  showAnalytics: true,
  showAlerts: true,
  showAgents: true,
  showMatters: true,
  showDocuments: true,
  compactCards: false,
};

const KEY = "lawmate:workspace-preferences:v1";
const EVENT = "lawmate:preferences-changed";

function read(): WorkspacePreferences {
  if (typeof window === "undefined") return DEFAULT_PREFERENCES;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return DEFAULT_PREFERENCES;
    const parsed = JSON.parse(raw) as Partial<WorkspacePreferences>;
    return { ...DEFAULT_PREFERENCES, ...parsed };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function writePreferences(next: Partial<WorkspacePreferences>) {
  if (typeof window === "undefined") return;
  const current = read();
  const merged = { ...current, ...next };
  window.localStorage.setItem(KEY, JSON.stringify(merged));
  window.dispatchEvent(new CustomEvent(EVENT, { detail: merged }));
}

export function useWorkspacePreferences() {
  const [prefs, setPrefs] = React.useState<WorkspacePreferences>(DEFAULT_PREFERENCES);
  const [hydrated, setHydrated] = React.useState(false);

  React.useEffect(() => {
    setPrefs(read());
    setHydrated(true);
    const onStorage = (e: StorageEvent) => {
      if (e.key === KEY) setPrefs(read());
    };
    const onCustom = (e: Event) => {
      const detail = (e as CustomEvent<WorkspacePreferences>).detail;
      if (detail) setPrefs(detail);
      else setPrefs(read());
    };
    window.addEventListener("storage", onStorage);
    window.addEventListener(EVENT, onCustom as EventListener);
    return () => {
      window.removeEventListener("storage", onStorage);
      window.removeEventListener(EVENT, onCustom as EventListener);
    };
  }, []);

  const update = React.useCallback((next: Partial<WorkspacePreferences>) => {
    writePreferences(next);
    setPrefs((p) => ({ ...p, ...next }));
  }, []);

  const reset = React.useCallback(() => {
    if (typeof window === "undefined") return;
    window.localStorage.removeItem(KEY);
    setPrefs(DEFAULT_PREFERENCES);
    window.dispatchEvent(new CustomEvent(EVENT, { detail: DEFAULT_PREFERENCES }));
  }, []);

  return { prefs, update, reset, hydrated };
}

export const WORKSPACE_LABELS: Record<WorkspaceKind, string> = {
  personal: "Personal Workspace",
  "law-firm": "Law Firm Workspace",
  "corporate-legal": "Corporate Legal Workspace",
  compliance: "Compliance Workspace",
  admin: "Administrative Workspace",
};

export const JURISDICTION_LABELS: Record<Jurisdiction, string> = {
  MY: "Malaysia",
  SG: "Singapore",
  UK: "United Kingdom",
  EU: "European Union",
  ASEAN: "ASEAN",
};

export const DATE_RANGE_LABELS: Record<DateRangePreset, string> = {
  today: "Today",
  "7d": "Last 7 Days",
  "30d": "Last 30 Days",
  "90d": "Last 90 Days",
  quarter: "This Quarter",
  year: "This Year",
  custom: "Custom Range",
};
