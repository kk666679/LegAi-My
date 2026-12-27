"use client";
import * as React from "react";
import { BaseEdge, EdgeLabelRenderer, getSmoothStepPath, type EdgeProps } from "@xyflow/react";
import { cn } from "@/lib/utils";
import type { WorkflowEdgeData } from "../types";

const LABEL_STYLES: Record<string, string> = {
  true: "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  approved: "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  success: "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  false: "border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-300",
  rejected: "border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-300",
  failure: "border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-300",
};

export function WorkflowEdge(props: EdgeProps) {
  const { id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, selected, markerEnd, data, label } = props;
  const [edgePath, labelX, labelY] = getSmoothStepPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition, borderRadius: 12 });
  const d = (data ?? {}) as WorkflowEdgeData;
  const edgeLabel = (d.conditionLabel ?? label) as string | undefined;
  const labelKey = String(edgeLabel ?? "").toLowerCase();
  const labelClass = LABEL_STYLES[labelKey] ?? "border-border bg-background text-muted-foreground";
  const animated = Boolean((props as any).animated);

  return (
    <>
      <BaseEdge id={id} path={edgePath} markerEnd={markerEnd} style={{ strokeWidth: selected ? 2.25 : 1.75, stroke: selected ? "hsl(var(--primary))" : "hsl(var(--muted-foreground) / 0.45)", strokeDasharray: d.kind === "conditional" ? "5 4" : undefined }} />
      {animated ? <circle r="3" fill="hsl(var(--primary))"><animateMotion dur="2.4s" repeatCount="indefinite" path={edgePath} /></circle> : null}
      {edgeLabel ? (
        <EdgeLabelRenderer>
          <div style={{ position: "absolute", transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`, pointerEvents: "all" }} className={cn("nodrag nopan rounded-full border px-2 py-0.5 text-[10px] font-medium shadow-sm", labelClass)}>
            {edgeLabel}
          </div>
        </EdgeLabelRenderer>
      ) : null}
    </>
  );
}
