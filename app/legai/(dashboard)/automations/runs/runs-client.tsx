"use client";
import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { RunList } from "@/components/automation";
import type { WorkflowRun } from "@/components/automation";
import { AutomationEmpty } from "@/components/automation";

export function AllRunsPage() {
  const router = useRouter();
  const [runs] = React.useState<WorkflowRun[]>([]);

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <h1 className="text-lg font-semibold">All runs</h1>
        <p className="text-xs text-muted-foreground">Every workflow execution across your workspace.</p>
      </header>
      <div className="p-4 lg:p-6">
        {runs.length === 0 ? (
          <AutomationEmpty
            title="No runs yet"
            description="Run a workflow from the builder to see execution history here."
            primaryAction={{ label: "Open automations", onClick: () => router.push("/legai/automations") }}
            secondaryAction={{ label: "Create workflow", onClick: () => router.push("/legai/automations/new") }}
          />
        ) : (
          <RunList runs={runs} />
        )}
        <p className="mt-4 text-[11px] text-muted-foreground">
          Data source: wire to <code className="font-mono">GET /api/automations/runs</code>.
        </p>
      </div>
    </div>
  );
}
