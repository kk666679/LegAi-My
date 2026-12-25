"use client";
import * as React from "react";
import { VersionList, AutomationEmpty, type WorkflowVersion } from "@/components/automation";

export function WorkflowVersionsPage({ id }: { id: string }) {
  const [versions] = React.useState<WorkflowVersion[]>([]);

  return (
    <div className="space-y-4 p-4 lg:p-6">
      <div>
        <h2 className="text-sm font-medium">Version history</h2>
        <p className="text-xs text-muted-foreground">Published snapshots of this workflow.</p>
      </div>
      {versions.length === 0 ? (
        <AutomationEmpty
          title="No versions yet"
          description="Save a version from the builder to track changes over time."
        />
      ) : (
        <VersionList versions={versions} />
      )}
      <p className="text-[11px] text-muted-foreground">
        Data source: wire to <code className="font-mono">GET /api/automations/{id}/versions</code>.
      </p>
    </div>
  );
}
