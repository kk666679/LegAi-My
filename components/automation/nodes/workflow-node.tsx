"use client";

import * as React from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  Pause,
  Play,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { WorkflowNode, NodePort } from "../types";
import { ACCENT_BG, ACCENT_BORDER, FALLBACK_ICON, NODE_ICONS } from "./node-icons";

const STATUS_RING: Record<string, string> = {
  idle: "",
  configured: "ring-1 ring-muted-foreground/20",
  ready: "ring-1 ring-emerald-500/30",
  queued: "ring-2 ring-muted-foreground/20",
  running: "ring-2 ring-blue-500/60 animate-pulse",
  success: "ring-2 ring-emerald-500/60",
  completed: "ring-2 ring-emerald-500/60",
  failed: "ring-2 ring-red-500/70",
  skipped: "ring-2 ring-muted-foreground/30 opacity-60",
  waiting: "ring-2 ring-amber-500/60",
  paused: "ring-2 ring-amber-500/60",
  waiting_for_approval: "ring-2 ring-pink-500/60",
};

const HANDLE_COLOR: Record<string, string> = {
  true: "!bg-emerald-500",
  false: "!bg-red-500",
  success: "!bg-emerald-500",
  failure: "!bg-red-500",
  approved: "!bg-emerald-500",
  rejected: "!bg-red-500",
  default: "!bg-primary",
};

function handleColor(type?: string) {
  return HANDLE_COLOR[type ?? "default"] ?? "!bg-primary";
}

function distribute(count: number, i: number) {
  if (count <= 1) return 50;
  return 12 + (i * (100 - 24)) / (count - 1);
}

export function WorkflowNodeView({ data, selected }: NodeProps<WorkflowNode>) {
  const Icon = data.icon ? NODE_ICONS[data.icon] ?? FALLBACK_ICON : FALLBACK_ICON;
  const accent = data.accent ?? "slate";
  const status = data.status ?? "idle";
  const inputs: NodePort[] = data.inputs ?? (data.kind === "trigger" ? [] : [{ id: "in" }]);
  const outputs: NodePort[] = data.outputs ?? (data.kind === "output" ? [] : [{ id: "out" }]);

  return (
    <div
      className={cn(
        "group relative flex w-[240px] flex-col rounded-lg border bg-card text-left shadow-sm transition-colors",
        ACCENT_BORDER[accent],
        selected && "ring-2 ring-primary/60",
        STATUS_RING[status],
      )}
    >
      {/* input handles */}
      {inputs.map((p, i) => (
        <Handle
          key={`in-${p.id}`}
          type="target"
          position={Position.Left}
          id={p.id}
          style={{ top: `${distribute(inputs.length, i)}%` }}
          className={cn("!size-2.5 !border-2 !bg-background", handleColor(p.type))}
          title={p.label}
        />
      ))}

      <div className="flex items-center gap-2.5 p-2.5">
        <span className={cn("grid size-8 shrink-0 place-items-center rounded-md", ACCENT_BG[accent])}>
          <Icon className="size-4" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex items-center gap-1.5">
            <span className="truncate text-sm font-medium">{data.title}</span>
            {status === "running" ? <Loader2 className="size-3 animate-spin text-blue-500" /> : null}
            {status === "success" || status === "completed" ? <CheckCircle2 className="size-3 text-emerald-500" /> : null}
            {status === "failed" ? <AlertCircle className="size-3 text-red-500" /> : null}
            {status === "waiting" || status === "paused" || status === "waiting_for_approval" ? <Pause className="size-3 text-amber-500" /> : null}
            {status === "queued" ? <Play className="size-3 text-muted-foreground" /> : null}
          </span>
          {data.description ? (
            <span className="mt-0.5 block truncate text-[11px] text-muted-foreground">
              {data.description}
            </span>
          ) : null}
        </span>
      </div>

      {/* output labels on right */}
      {outputs.length > 1 ? (
        <div className="border-t border-border/40 px-2.5 py-1 space-y-0.5">
          {outputs.map((p) => (
            <div key={`lbl-${p.id}`} className="flex items-center justify-end text-[10px] text-muted-foreground">
              <span className="truncate">{p.label ?? p.id}</span>
            </div>
          ))}
        </div>
      ) : null}

      {/* output handles */}
      {outputs.map((p, i) => (
        <Handle
          key={`out-${p.id}`}
          type="source"
          position={Position.Right}
          id={p.id}
          style={{ top: `${distribute(outputs.length, i)}%` }}
          className={cn("!size-2.5 !border-2 !bg-background", handleColor(p.type))}
          title={p.label}
        />
      ))}

      {data.errorMessage ? (
        <div className="border-t border-red-500/30 bg-red-500/5 px-2.5 py-1 text-[10px] text-red-600 dark:text-red-400">
          {data.errorMessage}
        </div>
      ) : null}
    </div>
  );
}

export const WorkflowNodeComponent = React.memo(WorkflowNodeView);
