"use client";
import * as React from "react";
import { toast } from "sonner";
import {
  AutomationBuilder,
  AutomationProvider,
  DEFAULT_TEMPLATES,
  type WorkflowMeta,
  type WorkflowNode,
  type Edge,
} from "@/components/automation";

export function BuilderPage({ id, templateId }: { id: string; templateId?: string }) {
  const [dark, setDark] = React.useState(true);

  const template = DEFAULT_TEMPLATES.find((t) => t.id === templateId) ?? DEFAULT_TEMPLATES[0];
  if (!template) return null;

  const meta: WorkflowMeta = {
    id,
    name: templateId ? template.name : `Workflow ${id.slice(-6)}`,
    description: templateId ? template.description : "New workflow draft",
    category: template.category,
    status: "draft",
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  };

  const initialNodes = (templateId ? template.nodes : []) as WorkflowNode[];
  const initialEdges = (templateId ? template.edges : []) as Edge[];

  return (
    <div className="h-full min-h-0">
      <AutomationProvider meta={meta} initialNodes={initialNodes} initialEdges={initialEdges}>
        <AutomationBuilder
          dark={dark}
          onToggleTheme={() => setDark((d) => !d)}
          onTestRun={async () => {
            toast.message("Test run queued (wire to POST /api/automations/:id/runs)");
          }}
          onRunAIAction={async (a) => {
            toast.message(`AI action: ${a.label} (not wired)`);
          }}
        />
      </AutomationProvider>
    </div>
  );
}
