"use client";
import * as React from "react";
import {
  HITLHeader,
  HITLShell,
  HITLStatsCards,
  HITLThroughputChart,
  HITLSlAComplianceChart,
  HITLError,
  HITLLoading,
  useHITLQueue,
} from "@/components/hitl";

export function HITLAnalyticsPage() {
  const { requests, stats, loading, error, reload } = useHITLQueue({ scope: "all" });

  const byDay = React.useMemo(() => {
    const map = new Map<string, { received: number; decided: number }>();
    for (const r of requests) {
      const day = r.createdAt.slice(0, 10);
      const cur = map.get(day) ?? { received: 0, decided: 0 };
      cur.received += 1;
      if (["approved", "rejected", "executed", "cancelled"].includes(r.status)) cur.decided += 1;
      map.set(day, cur);
    }
    return [...map.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .slice(-14)
      .map(([period, v]) => ({ period, ...v }));
  }, [requests]);

  const slaBuckets = React.useMemo(() => {
    const buckets = [
      { bucket: "< 1h", count: 0, color: "hsl(160 84% 39%)" },
      { bucket: "1-4h", count: 0, color: "hsl(217 91% 60%)" },
      { bucket: "4-24h", count: 0, color: "hsl(38 92% 50%)" },
      { bucket: "> 24h / breached", count: 0, color: "hsl(0 84% 60%)" },
    ];
    for (const r of requests) {
      if (!r.sla) continue;
      const hrs = r.sla.hoursAllowed;
      const idx = r.sla.breached ? 3 : hrs < 1 ? 0 : hrs < 4 ? 1 : hrs < 24 ? 2 : 3;
      buckets[idx]!.count += 1;
    }
    return buckets.filter((b) => b.count > 0 || buckets.some((x) => x.count > 0));
  }, [requests]);

  return (
    <HITLShell
      header={<HITLHeader title="HITL analytics" description="Current review queue metrics and activity." />}
    >
      <div className="space-y-4 p-4 lg:p-6">
        {error ? <HITLError description={error} onRetry={reload} /> : null}
        {loading && !stats ? <HITLLoading /> : null}
        {stats ? <HITLStatsCards stats={stats} /> : null}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <HITLThroughputChart data={byDay} />
          <HITLSlAComplianceChart data={slaBuckets} />
        </div>
      </div>
    </HITLShell>
  );
}
