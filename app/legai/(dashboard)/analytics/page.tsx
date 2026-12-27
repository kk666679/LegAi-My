"use client";

import * as React from "react";
import { useMattersList } from "@/components/matters";
import { useDocumentLibrary, DEFAULT_DOCUMENT_FILTERS } from "@/hooks/useDocuments";
import type { MatterStatus } from "@/components/matters/types";
import { MatterStatusChart } from "@/components/charts";
import {
  PageHeader,
  MetricCard,
  EmptyState,
  DashboardSkeleton,
} from "@/components/shared";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import { Scale, FileText, AlertTriangle, Clock, Users } from "lucide-react";

const MATTER_STATUSES: Array<{
  key: MatterStatus;
  field: string;
  label: string;
}> = [
  { key: "open", field: "open", label: "Open" },
  { key: "on-hold", field: "onHold", label: "On hold" },
  { key: "pending", field: "pending", label: "Pending" },
  { key: "closed", field: "closed", label: "Closed" },
];

const DOMAINS = [
  {
    href: "/legai/agents/analytics",
    label: "Agents analytics",
    description: "Agent runs, success rates and HITL escalations.",
    icon: Users,
  },
  {
    href: "/legai/research/analytics",
    label: "Research analytics",
    description: "Legal research volumes, citations and authority coverage.",
    icon: Clock,
  },
  {
    href: "/legai/contracts/analytics",
    label: "Contracts analytics",
    description: "Contract lifecycle, renewals and review status.",
    icon: FileText,
  },
  {
    href: "/legai/hitl/analytics",
    label: "HITL analytics",
    description: "Pending approvals, escalations and review turnaround.",
    icon: AlertTriangle,
  },
];

function errorMessage(error: unknown): string {
  if (typeof error === "string") return error;
  if (error instanceof Error) return error.message;
  return "An unknown error occurred.";
}

function ErrorBlock({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  return (
    <Card>
      <CardContent className="p-4 space-y-3">
        <CardHeader>
          <CardTitle className="text-sm text-destructive">
            Could not load analytics
          </CardTitle>
        </CardHeader>
        <p className="text-sm text-muted-foreground">{errorMessage(error)}</p>
        <button
          className="underline text-sm text-primary"
          onClick={onRetry}
        >
          Try again
        </button>
      </CardContent>
    </Card>
  );
}

export default function AnalyticsPage() {
  const {
    matters,
    stats,
    deadlines,
    tasks,
    loading,
    error,
    reload,
  } = useMattersList({});
  const { total: docsTotal, isLoading: docsLoading, error: docsError } =
    useDocumentLibrary(DEFAULT_DOCUMENT_FILTERS);

  const defaultStats = stats ?? {
    total: 0,
    open: 0,
    onHold: 0,
    pending: 0,
    closed: 0,
    deadlinesThisWeek: 0,
  };

  const counts: Record<string, number> = {
    open: defaultStats.open,
    onHold: defaultStats.onHold,
    pending: defaultStats.pending,
    closed: defaultStats.closed,
  };
  const isLoading = loading || docsLoading;
  const queryError = error ?? docsError;
  const chartData = MATTER_STATUSES.map((s) => ({
    status: s.key,
    count: counts[s.field] ?? 0,
  }));

  if (isLoading) {
    return <div className="p-4 sm:p-6 lg:p-8"><DashboardSkeleton /></div>;
  }
  if (queryError) {
    return <ErrorBlock error={queryError} onRetry={reload} />;
  }

  const isEmpty = !matters?.length && docsTotal === 0;
  if (isEmpty) {
    return (
      <div className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-3xl">
        <PageHeader
          title="Workspace analytics"
          description="Aggregate metrics for matters, documents and analytics across your workspace."
        />
        <EmptyState
          icon={Scale}
          title="No workspace data yet"
          description="Create a matter or upload a document to see analytics here."
          action="Create matter"
          actionHref="/legai/matters/new"
        />
      </div>
    );
  }

  return (
    <div className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-7xl">
      <PageHeader
        title="Workspace analytics"
        description="Aggregate metrics for matters, documents and analytics across your workspace."
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label="Total matters"
          value={defaultStats.total}
          icon={Scale}
        />
        <MetricCard label="Active matters" value={defaultStats.open} icon={Scale} />
        <MetricCard
          label="Documents"
          value={docsTotal}
          icon={FileText}
        />
        <MetricCard
          label="Deadlines this week"
          value={defaultStats.deadlinesThisWeek}
          icon={Clock}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Matter status distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <MatterStatusChart data={chartData} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Status breakdown</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {MATTER_STATUSES.map((s) => (
              <div key={s.key} className="flex items-center justify-between py-2">
                <span className="text-muted-foreground">{s.label}</span>
                <Badge variant="outline">{counts[s.field] ?? 0}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {DOMAINS.map((d) => (
          <Card key={d.href}>
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <d.icon className="size-5 text-muted-foreground shrink-0" />
                <div>
                  <Link
                    href={d.href}
                    className="text-sm font-medium hover:underline"
                  >
                    {d.label}
                  </Link>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {d.description}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Recent activity</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              {matters.length} matter{(matters.length === 1 ? "" : "s")} and
              {docsTotal} document{(docsTotal === 1 ? "" : "s")} are tracked
              in this workspace.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
