"use client";

import * as React from "react";
import { useMattersList } from "@/components/matters";
import { apiClient } from "@/clients";
import {
  PageHeader,
  EmptyState,
  ListSkeleton,
} from "@/components/shared";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Bell, Clock, Activity } from "lucide-react";

interface AlertRow {
  id: string;
  matter_id: string;
  title: string;
  description?: string | null;
  severity: string;
  status: string;
  created_at?: string | null;
}

function severityVariant(severity: string) {
  const s = severity.toLowerCase();
  if (s === "high" || s === "critical") return "destructive";
  if (s === "medium") return "secondary";
  return "outline";
}

function statusVariant(status: string) {
  const s = status.toLowerCase();
  if (s === "open") return "default";
  if (s === "acknowledged") return "outline";
  return "secondary";
}

function formatDate(value: string | undefined | null) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString("en-MY", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return value;
  }
}

export default function MonitorPage() {
  const { matters, loading, error, reload } = useMattersList({});

  const [matterId, setMatterId] = React.useState<string | null>(null);

  const alertsQuery = apiClient.matters.getAlerts.useQuery(
    matterId ? { matterId } : undefined,
    { enabled: Boolean(matterId), staleTime: 30_000 },
  );
  const alerts = (alertsQuery.data as AlertRow[] | undefined) ?? [];
  const openAlerts = alerts.filter((a) => a.status.toLowerCase() === "open");

  if (loading) {
    return <div className="p-4 sm:p-6 lg:p-8"><ListSkeleton rows={6} /></div>;
  }
  if (error) {
    return (
      <div className="p-4 sm:p-6 lg:p-8 max-w-3xl">
        <PageHeader
          title="Monitoring & alerts"
          description="Track high-severity alerts across your matters."
        />
        <Card>
          <CardContent className="p-4 space-y-3">
            <CardHeader>
              <CardTitle className="text-sm text-destructive">
                Could not load monitoring data
              </CardTitle>
            </CardHeader>
            <p className="text-sm text-muted-foreground">
              {typeof error === "string"
                ? error
                : "An unknown error occurred."}
            </p>
            <button className="underline text-sm text-primary" onClick={reload}>
              Try again
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-4xl">
      <PageHeader
        title="Monitoring & alerts"
        description="Track high-severity alerts across your matters and act on items needing review."
      />

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Select a matter</CardTitle>
          <CardDescription>
            Choose a matter to view its alerts, severity and status.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {!matters?.length ? (
            <EmptyState
              icon={Activity}
              title="No matters yet"
              description="Create a matter to begin monitoring alerts."
              action="Create matter"
              actionHref="/legai/matters/new"
            />
          ) : (
            <Select
              defaultValue={matters[0]?.id ?? null}
              onValueChange={(v) => setMatterId(v ?? null)}
            >
              <SelectTrigger className="w-full sm:w-64">
                <SelectValue placeholder="Select a matter" />
              </SelectTrigger>
              <SelectContent>
                {matters.map((m) => (
                  <SelectItem key={m.id} value={m.id}>
                    {m.name} ({m.matterNumber})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </CardContent>
      </Card>

      {matterId ? (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Alerts</CardTitle>
            </CardHeader>
            <CardContent>
              {alertsQuery.isFetching && !alerts.length && <ListSkeleton rows={4} />}
              {!alertsQuery.isFetching && alerts.length === 0 && (
                <EmptyState
                  icon={Bell}
                  title="No alerts"
                  description="No alerts have been recorded for this matter."
                  action="Open matter"
                  actionHref={`/legai/matters/${matterId}`}
                />
              )}
              <div className="space-y-2">
                {openAlerts.length > 0 && (
                  <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                    {openAlerts.length} open alert{(openAlerts.length === 1 ? "" : "s")}
                  </div>
                )}
                {alerts.map((a) => (
                  <Card key={a.id} className="border-sm p-3">
                    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 text-sm font-medium">
                          {a.title}
                          <Badge variant={severityVariant(a.severity)} className="text-[10px]">
                            {a.severity}
                          </Badge>
                          <Badge variant={statusVariant(a.status)} className="text-[10px]">
                            {a.status}
                          </Badge>
                        </div>
                        {a.description ? (
                          <p className="mt-1 text-sm text-muted-foreground line-clamp-2">
                            {a.description}
                          </p>
                        ) : null}
                        <div className="mt-2 flex items-center gap-3 text-xs text-muted-foreground">
                          <span>Matter: {a.matter_id}</span>
                          <span>{formatDate(a.created_at)}</span>
                        </div>
                      </div>
                      <Link
                        href={`/legai/matters/${a.matter_id}`}
                        className="text-sm text-primary hover:underline"
                      >
                        Open matter
                      </Link>
                    </div>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Related views</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <Link
                  href="/legai/matters"
                  className="flex items-center gap-2 text-sm hover:underline"
                >
                  <Activity className="size-4" /> All matters
                </Link>
                <Link
                  href="/legai/risk"
                  className="flex items-center gap-2 text-sm hover:underline"
                >
                  <Clock className="size-4" /> Risk & compliance
                </Link>
                <Link
                  href="/legai/hitl/inbox"
                  className="flex items-center gap-2 text-sm hover:underline"
                >
                  <Clock className="size-4" /> Approvals inbox
                </Link>
              </CardContent>
            </Card>
          </div>
        </>
      ) : null}
    </div>
  );
}
