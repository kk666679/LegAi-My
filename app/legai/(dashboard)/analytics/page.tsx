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
import { useTranslation } from "@/i18n/hooks/use-translation";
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

function ErrorBlock({ error, onRetry, t }: { error: unknown; onRetry: () => void; t: (k: string, vars?: Record<string, unknown>, d?: string) => string }) {
  return (
    <Card>
      <CardContent className="p-4 space-y-3">
        <CardHeader>
          <CardTitle className="text-sm text-destructive">
            {t("analytics.loadErrorTitle", undefined, "Could not load analytics")}
          </CardTitle>
        </CardHeader>
        <p className="text-sm text-muted-foreground">{errorMessage(error)}</p>
        <button
          className="underline text-sm text-primary"
          onClick={onRetry}
        >
          {t("analytics.actions.retry", undefined, "Try again")}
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
  const { t } = useTranslation("dashboard");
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
    return <ErrorBlock error={queryError} onRetry={reload} t={t} />;
  }

  const isEmpty = !matters?.length && docsTotal === 0;
  if (isEmpty) {
    return (
      <div className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-3xl">
        <PageHeader
          title={t("analytics.title", undefined, "Workspace analytics")}
          description={t("analytics.description", undefined, "Aggregate metrics for matters, documents and analytics across your workspace.")}
        />
        <EmptyState
          icon={Scale}
          title={t("analytics.empty.title", undefined, "No workspace data yet")}
          description={t("analytics.empty.description", undefined, "Create a matter or upload a document to see analytics here.")}
          action={t("analytics.empty.action", undefined, "Create matter")}
          actionHref="/legai/matters/new"
        />
      </div>
    );
  }

  return (
    <div className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-7xl">
      <PageHeader
        title={t("analytics.title", undefined, "Workspace analytics")}
        description={t("analytics.description", undefined, "Aggregate metrics for matters, documents and analytics across your workspace.")}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label={t("analytics.metric.totalMatters", undefined, "Total matters")}
          value={defaultStats.total}
          icon={Scale}
        />
        <MetricCard label={t("analytics.metric.activeMatters", undefined, "Active matters")} value={defaultStats.open} icon={Scale} />
        <MetricCard
          label={t("analytics.metric.documents", undefined, "Documents")}
          value={docsTotal}
          icon={FileText}
        />
        <MetricCard
          label={t("analytics.metric.deadlinesThisWeek", undefined, "Deadlines this week")}
          value={defaultStats.deadlinesThisWeek}
          icon={Clock}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">{t("analytics.card.matterStatusDistribution", undefined, "Matter status distribution")}</CardTitle>
          </CardHeader>
          <CardContent>
            <MatterStatusChart data={chartData} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">{t("analytics.card.statusBreakdown", undefined, "Status breakdown")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {MATTER_STATUSES.map((s) => (
              <div key={s.key} className="flex items-center justify-between py-2">
                <span className="text-muted-foreground">{t(`analytics.status.${s.key}`, undefined, s.label)}</span>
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
                      {t(`analytics.domains.${d.label.toLowerCase().replace(/\s+/g, "")}`, undefined, d.label)}
                    </Link>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {t(`analytics.domains.${d.label.toLowerCase().replace(/\s+/g, "")}Desc`, undefined, d.description)}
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
            <CardTitle className="text-sm">{t("analytics.card.recentActivity", undefined, "Recent activity")}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              {matters.length} {matters.length === 1 ? t("analytics.matterSingular", undefined, "matter") : t("analytics.matterPlural", undefined, "matters")} and
              {docsTotal} {docsTotal === 1 ? t("analytics.documentSingular", undefined, "document") : t("analytics.documentPlural", undefined, "documents")} {t("analytics.trackedInWorkspace", undefined, "are tracked in this workspace.")}
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
