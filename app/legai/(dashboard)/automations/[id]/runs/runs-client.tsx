"use client";
import * as React from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { RunList, AutomationEmpty, type WorkflowRun } from "@/components/automation";

export function WorkflowRunsPage({ id }: { id: string }) {
  const [runs] = React.useState<WorkflowRun[]>([]);

  return (
    <div className="space-y-4 p-4 lg:p-6">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-medium">Run history</h2>
          <p className="text-xs text-muted-foreground">Executions for this workflow.</p>
        </div>
        <Button asChild size="sm" variant="outline">
          <Link href={`/legai/automations/${id}/builder`}>Open builder</Link>
        </Button>
      </div>
      {runs.length === 0 ? (
        <AutomationEmpty
          title="No runs for this workflow"
          description="Start a test run from the builder to capture execution history."
          primaryAction={{ label: "Open builder", onClick: () => { window.location.href = `/legai/automations/${id}/builder`; } }}
        />
      ) : (
        <RunList runs={runs} />
      )}
      <p className="text-[11px] text-muted-foreground">
        Data source: wire to <code className="font-mono">GET /api/automations/{id}/runs</code>.
      </p>
    </div>
  );
}
