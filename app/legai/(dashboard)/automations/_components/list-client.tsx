"use client";
import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Plus, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  AutomationLibrary,
  AutomationStatsBar,
  WorkflowSearch,
  useAutomationList,
  type ViewMode,
  type WorkflowMeta,
} from "@/components/automation";
import { toast } from "sonner";

export function AutomationsListPage() {
  const router = useRouter();
  const [view, setView] = React.useState<ViewMode>("grid");
  const [query, setQuery] = React.useState("");
  const { workflows, statsById, loading, error } = useAutomationList({ query });

  const stats = React.useMemo(() => {
    const total = workflows.length;
    const active = workflows.filter((w) => w.status === "active").length;
    const draft = workflows.filter((w) => w.status === "draft").length;
    const runs24h = Object.values(statsById).reduce((sum, s) => sum + (s.activeRuns ?? 0), 0);
    const rated = Object.values(statsById).filter((s) => s.totalRuns > 0);
    const successRate = rated.length
      ? rated.reduce((sum, s) => sum + s.successRate, 0) / rated.length
      : 0;
    return { total, active, draft, runs24h, successRate };
  }, [workflows, statsById]);

  const open = (w: WorkflowMeta) => router.push(`/legai/automations/${w.id}/builder`);
  const run = (w: WorkflowMeta) => {
    toast.success(`Run queued for “${w.name}”`);
    router.push(`/legai/automations/${w.id}/runs`);
  };

  return (
    <div className="flex h-full flex-col">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border/60 px-4 py-3">
        <div>
          <h1 className="text-lg font-semibold">Automations</h1>
          <p className="text-xs text-muted-foreground">Design, test, and run legal workflows.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button size="sm" variant="outline" className="gap-1.5" onClick={() => toast.message("Import workflow JSON from the builder")}>
            <Upload className="size-3.5" />Import
          </Button>
          <Button asChild size="sm" className="gap-1.5">
            <Link href="/legai/automations/new"><Plus className="size-3.5" />New workflow</Link>
          </Button>
        </div>
      </header>
      <div className="space-y-4 p-4 lg:p-6">
        <AutomationStatsBar stats={stats} />
        <WorkflowSearch value={query} onChange={setQuery} />
        {error ? (
          <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/5 p-3 text-xs text-destructive">{error}</div>
        ) : (
          <AutomationLibrary
            workflows={workflows}
            statsById={statsById}
            view={view}
            onViewChange={setView}
            onOpen={open}
            onRun={run}
            emptyAction={{ label: "Create workflow", onClick: () => router.push("/legai/automations/new") }}
          />
        )}
        {loading ? <p className="text-xs text-muted-foreground">Loading workflows…</p> : null}
      </div>
    </div>
  );
}
