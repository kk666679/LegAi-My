"use client";
import * as React from "react";
import type { Matter, MatterDeadline, MatterFilters, MatterSort, MatterStats, MatterTask } from "../types";
import { apiClient } from "@/clients";

export interface UseMattersListOptions {
  filters?: MatterFilters;
  sort?: MatterSort;
  scope?: string;
  pageSize?: number;
}

export interface UseMattersListResult {
  matters: Matter[];
  stats: MatterStats | null;
  deadlines: MatterDeadline[];
  tasks: MatterTask[];
  loading: boolean;
  error?: string;
  reload: () => void;
}

export function useMattersList(options: UseMattersListOptions = {}): UseMattersListResult {
  const { filters, sort, scope = "all" } = options;
  const [matters, setMatters] = React.useState<Matter[]>([]);
  const [stats, setStats] = React.useState<MatterStats | null>(null);
  const [deadlines, setDeadlines] = React.useState<MatterDeadline[]>([]);
  const [tasks, setTasks] = React.useState<MatterTask[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string>();
  const [tick, setTick] = React.useState(0);

  const reload = React.useCallback(() => setTick((t) => t + 1), []);

  const status = filters?.status?.[0];
  const priority = filters?.priority?.[0];

  const { data: mattersData, isLoading: mattersLoading, error: mattersError } = apiClient.matters.list.useQuery({
    status: status as any,
    matterType: filters?.practiceArea?.[0] as any,
    priority: priority as any,
    assignedTo: scope === "mine" ? "me" : undefined,
    search: filters?.query,
    limit: 20,
  });

  const { data: statsData, isLoading: statsLoading } = apiClient.matters.stats.useQuery(undefined, { staleTime: 30_000 });

  const { data: attentionData, isLoading: attentionLoading } = apiClient.matters.getAttentionRequired.useQuery(undefined, { staleTime: 30_000 });

  React.useEffect(() => {
    if (mattersLoading) {
      setLoading(true);
      return;
    }

    if (mattersError) {
      setError((mattersError as Error).message);
      setLoading(false);
      return;
    }

    const mappedMatters: Matter[] = (mattersData?.matters ?? []).map((m: any) => ({
      id: m.id,
      matterNumber: m.matterNumber ?? m.id?.slice(0, 8) ?? "—",
      name: m.title ?? m.name ?? "Untitled matter",
      description: m.description ?? undefined,
      status: (m.status ?? "open") as Matter["status"],
      priority: (m.priority ?? "normal") as Matter["priority"],
      practiceArea: m.matterType ?? m.practiceArea ?? "General",
      jurisdiction: m.jurisdiction ?? undefined,
      court: m.court ?? undefined,
      caseNumber: m.caseNumber ?? m.case_number ?? undefined,
      clientId: m.clientId ?? undefined,
      clientName: m.client?.name ?? undefined,
      leadId: m.assignedTo ?? undefined,
      openedAt: m.openedAt ?? m.createdAt ?? new Date().toISOString(),
      updatedAt: m.updatedAt ?? m.openedAt ?? new Date().toISOString(),
      closedAt: m.closedAt ?? undefined,
      nextDeadlineAt: m.deadlineAt ?? undefined,
      tags: [],
      favorite: false,
      conflictFlagged: false,
    }));

    setMatters(mappedMatters);

    const s: any = statsData;
    setStats(
      s
        ? {
            total: s.total ?? 0,
            open: (s.byStatus?.open ?? 0) + (s.byStatus?.active ?? 0),
            onHold: s.byStatus?.on_hold ?? s.byStatus?.onHold ?? 0,
            pending: s.byStatus?.pending ?? 0,
            closed: (s.byStatus?.closed ?? 0) + (s.byStatus?.archived ?? 0),
            conflictsFlagged: 0,
            deadlinesThisWeek: (attentionData?.deadlineSoon ?? attentionData?.deadline_soon ?? []).length ?? 0,
            unbilledHours: 0,
            outstandingBalance: 0,
          }
        : null,
    );

    if (attentionData) {
      const soon = (attentionData.deadlineSoon ?? attentionData.deadline_soon ?? []) as any[];
      setDeadlines(
        soon.slice(0, 10).map((d: any) => ({
          id: d.id,
          matterId: d.id ?? d.matterId,
          title: d.title ?? "Deadline",
          kind: "filing" as const,
          dueAt: d.deadlineAt ?? d.deadline_at ?? new Date().toISOString(),
          completed: false,
        }))
      );
    }

    setTasks([]);
    setLoading(false);
    setError(undefined);
  }, [mattersData, mattersLoading, mattersError, statsData, attentionData, tick]);

  return { matters, stats, deadlines, tasks, loading, error, reload };
}