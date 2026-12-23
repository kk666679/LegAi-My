"use client";
import * as React from "react";
import { KpiCard } from "@/components/charts";
import { Activity, Clock, CheckCircle2, TrendingUp } from "lucide-react";

export function WorkflowAnalyticsPage({ id }: { id: string }) {
  return (
    <div className="space-y-4 p-4 lg:p-6">
      <div>
        <h2 className="text-sm font-medium">Analytics</h2>
        <p className="text-xs text-muted-foreground">Performance for workflow <span className="font-mono">{id}</span>.</p>
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="Total runs" value="0" icon={<Activity className="size-4" />} />
        <KpiCard label="Success rate" value="—" icon={<CheckCircle2 className="size-4" />} color="hsl(160 84% 39%)" />
        <KpiCard label="Avg duration" value="—" icon={<Clock className="size-4" />} color="hsl(32 95% 44%)" />
        <KpiCard label="Runs (7d)" value="0" icon={<TrendingUp className="size-4" />} color="hsl(262 83% 58%)" />
      </div>
      <p className="text-[11px] text-muted-foreground">
        Wire to <code className="font-mono">GET /api/automations/{id}/metrics</code>.
      </p>
    </div>
  );
}
