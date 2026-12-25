"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useAutomationList } from "@/components/automation";
import { AutomationShell, AutomationHeader, AutomationToolbar, AutomationLibrary } from "@/components/automation";

export default function AutomationsPage() {
  const router = useRouter();
  const { workflows, statsById, loading, error } = useAutomationList({});
  const [view, setView] = React.useState<"grid" | "list" | "table">("grid");

  return (
    <AutomationShell
      header={<AutomationHeader title="Automations" subtitle="Workflow automation centre" />}
      toolbar={<AutomationToolbar />}
      canvas={
        <div className="p-4">
          {error && <div className="text-sm text-destructive">{error}</div>}
          <AutomationLibrary
            workflows={workflows}
            statsById={statsById}
            view={view}
            onViewChange={setView}
            onOpen={(w) => router.push(`/legai/automations/${w.id}`)}
            emptyAction={{ label: "Create workflow", onClick: () => router.push("/legai/automations/new") }}
          />
          {loading && <div className="text-sm text-muted-foreground mt-2">Loading…</div>}
        </div>
      }
    />
  );
}
