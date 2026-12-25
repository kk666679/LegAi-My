"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useMattersList } from "@/components/matters";
import { MattersOverview } from "@/components/matters";
import { PageHeader } from "@/components/shared";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MetricCard } from "@/components/shared";
import { MatterStatusChart } from "@/components/charts";
import {
  Briefcase, FileText, FileCheck, Clock, AlertTriangle, Activity, Sparkles,
} from "lucide-react";
import Link from "next/link";

export default function OverviewPage() {
  const router = useRouter();
  const { matters, stats, deadlines, tasks, loading, error, reload } = useMattersList({});

  const defaultStats = stats ?? {
    total: 0, open: 0, onHold: 0, pending: 0, closed: 0,
    conflictsFlagged: 0, deadlinesThisWeek: 0, unbilledHours: 0, outstandingBalance: 0,
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back`}
        description="Your legal operating workspace — matters, documents, contracts and AI in one place."
        actions={
          <div className="flex gap-2">
            <Button onClick={() => router.push("/legai/matters/new")}>
              <Briefcase className="mr-2 size-4" /> New Matter
            </Button>
            <Button variant="outline" onClick={() => router.push("/legai/documents/new")}>
              <FileText className="mr-2 size-4" /> New Document
            </Button>
          </div>
        }
      />

      {/* Action centre */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-base">Action Centre</CardTitle>
          <Badge variant="secondary">{deadlines.length + tasks.length} items</Badge>
        </CardHeader>
        <CardContent className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {[
            { label: "Pending approvals", href: "/legai/hitl/inbox", icon: AlertTriangle },
            { label: "Documents awaiting review", href: "/legai/documents", icon: FileText },
            { label: "Upcoming deadlines", href: "/legai/matters/deadlines", icon: Clock },
            { label: "Matters requiring attention", href: "/legai/matters", icon: Briefcase },
            { label: "Contract renewal alerts", href: "/legai/contracts/renewals", icon: FileCheck },
            { label: "AI recommendations", href: "/legai/assistant", icon: Sparkles },
          ].map((a) => (
            <Link
              key={a.label}
              href={a.href}
              className="flex items-center gap-3 rounded-lg border border-border/60 p-3 hover:bg-muted/50 transition"
            >
              <a.icon className="size-4 text-primary" />
              <span className="text-sm font-medium">{a.label}</span>
            </Link>
          ))}
        </CardContent>
      </Card>

      {/* Key metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Active matters" value={defaultStats.open} icon={Briefcase} />
        <MetricCard label="Matters completed" value={defaultStats.closed} icon={Briefcase} />
        <MetricCard label="Pending tasks" value={tasks.length} icon={Clock} />
        <MetricCard label="Upcoming deadlines" value={deadlines.length} icon={AlertTriangle} />
      </div>

      {loading && <div className="text-sm text-muted-foreground">Loading workspace data…</div>}
      {error && <div className="text-sm text-destructive">{error}</div>}

      <MattersOverview
        stats={defaultStats}
        recent={matters.slice(0, 6)}
        deadlines={deadlines}
        tasks={tasks}
        onNewMatter={() => router.push("/legai/matters/new")}
        onViewAllMatters={() => router.push("/legai/matters")}
        onOpenMatter={(m) => router.push(`/legai/matters/${m.id}`)}
        onOpenDeadline={(d) => router.push("/legai/matters/deadlines")}
        onOpenTask={(t) => router.push("/legai/matters")}
      />

      <Card>
        <CardHeader><CardTitle className="text-base">Matter status distribution</CardTitle></CardHeader>
        <CardContent>
          <MatterStatusChart data={[
            { status: "open", count: defaultStats.open },
            { status: "on-hold", count: defaultStats.onHold },
            { status: "pending", count: defaultStats.pending },
            { status: "closed", count: defaultStats.closed },
          ]} />
        </CardContent>
      </Card>

      {/* Recent activity */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Recent Activity</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <div className="flex items-center gap-2"><Activity className="size-4" /> Matter updates, document uploads and AI sessions will appear here.</div>
        </CardContent>
      </Card>
    </div>
  );
}


