"use client";
import * as React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { ValidationIssue, ValidationResult } from "../types";

export function ValidationPanel({ result, onClose, onSelectNode }: { result: ValidationResult; onClose: () => void; onSelectNode?: (nodeId: string) => void }) {
  const errors = result.issues.filter((i: ValidationIssue) => i.severity === "error");
  const warnings = result.issues.filter((i: ValidationIssue) => i.severity === "warning");
  const infos = result.issues.filter((i: ValidationIssue) => i.severity === "info");
  return (
    <div className="border-t border-border/60 bg-background">
      <div className="flex items-center justify-between px-3 py-2">
        <div className="flex items-center gap-2">
          {result.ok ? <CheckCircle2 className="size-4 text-emerald-500" /> : <AlertCircle className="size-4 text-red-500" />}
          <span className="text-sm font-medium">{result.ok ? "Validation passed" : "Validation issues found"}</span>
          <span className="text-xs text-muted-foreground">{errors.length} errors · {warnings.length} warnings · {infos.length} info</span>
        </div>
        <Button size="icon" variant="ghost" className="size-7" onClick={onClose} aria-label="Close validation"><X className="size-4" /></Button>
      </div>
      {result.issues.length > 0 ? (
        <ul className="max-h-44 overflow-y-auto border-t border-border/40 px-2 py-1">
          {result.issues.map((issue: ValidationIssue) => (
            <li key={issue.id}>
              <button type="button" className={cn("flex w-full items-start gap-2 rounded px-2 py-1.5 text-left text-xs hover:bg-accent/50", issue.nodeId && "cursor-pointer")} onClick={() => issue.nodeId && onSelectNode?.(issue.nodeId)}>
                {issue.severity === "error" ? <AlertCircle className="mt-0.5 size-3.5 shrink-0 text-red-500" /> : issue.severity === "warning" ? <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-amber-500" /> : <Info className="mt-0.5 size-3.5 shrink-0 text-blue-500" />}
                <span className="flex-1">{issue.message}</span>
                {issue.nodeId ? <span className="shrink-0 text-muted-foreground">Go to node</span> : null}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="border-t border-border/40 px-3 py-2 text-xs text-muted-foreground">No issues detected. Workflow graph is ready for a test run.</p>
      )}
    </div>
  );
}
