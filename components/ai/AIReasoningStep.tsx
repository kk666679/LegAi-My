"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { ChevronRight, CheckCircle2, Loader2, AlertTriangle } from "lucide-react";

export type ReasoningStepType =
  | "issue"
  | "rule"
  | "application"
  | "conclusion"
  | "evidence"
  | "citation";

interface AIReasoningStepProps {
  type: ReasoningStepType;
  title: string;
  content: string;
  status?: "pending" | "active" | "complete" | "error";
  confidence?: number;
  citations?: string[];
  className?: string;
}

const STEP_CONFIG: Record<ReasoningStepType, { label: string; icon: React.ReactNode; color: string }> = {
  issue: { label: "Issue", icon: <AlertTriangle className="size-4" />, color: "text-amber-600 dark:text-amber-400" },
  rule: { label: "Rule", icon: <ChevronRight className="size-4" />, color: "text-blue-600 dark:text-blue-400" },
  application: { label: "Application", icon: <ChevronRight className="size-4" />, color: "text-indigo-600 dark:text-indigo-400" },
  conclusion: { label: "Conclusion", icon: <CheckCircle2 className="size-4" />, color: "text-green-600 dark:text-green-400" },
  evidence: { label: "Evidence", icon: <ChevronRight className="size-4" />, color: "text-purple-600 dark:text-purple-400" },
  citation: { label: "Citation", icon: <ChevronRight className="size-4" />, color: "text-cyan-600 dark:text-cyan-400" },
};

const STATUS_ICON: Record<string, React.ReactNode> = {
  pending: <Loader2 className="size-3.5 animate-spin" />,
  active: <Loader2 className="size-3.5 animate-pulse" />,
  complete: <CheckCircle2 className="size-3.5" />,
  error: <AlertTriangle className="size-3.5" />,
};

export function AIReasoningStep({
  type,
  title,
  content,
  status = "pending",
  confidence,
  citations,
  className,
}: AIReasoningStepProps) {
  const config = STEP_CONFIG[type];
  const isComplete = status === "complete";

  return (
    <div
      className={cn(
        "group relative flex flex-col gap-3 rounded-xl border border-border/50 bg-card/50 p-4 transition-colors hover:border-accent/30",
        className
      )}
    >
      <div className="flex items-start gap-3">
        <div className="flex size-9 items-center justify-center rounded-lg bg-black/5">
          {config.icon}
        </div>
        <div className="flex flex-col gap-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className={cn("text-xs font-semibold uppercase tracking-wider", config.color)}>
              {config.label}
            </span>
            <BadgeStatus status={status} />
            {confidence != null && (
              <span className="text-[10px] font-medium text-muted-foreground/70">
                {Math.round(confidence)}%
              </span>
            )}
          </div>
          <h4 className="font-heading font-medium text-sm text-foreground leading-snug">
            {title}
          </h4>
        </div>
      </div>

      <div className="prose prose-xs max-w-none text-muted-foreground/90 leading-relaxed">
        {content}
      </div>

      {citations?.length && (
        <div className="mt-3 pt-3 border-t border-border/40 flex flex-wrap gap-2">
          {citations.map((cite, i) => (
            <span
              key={i}
              className="inline-flex items-center gap-1 rounded-full border border-border/60 bg-black/5 px-2 py-0.5 text-[10px] text-muted-foreground/80 hover:text-foreground transition-colors"
            >
              <span className="size-2.5 rounded-full bg-current opacity-40" />
              {cite}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function BadgeStatus({ status }: { status: string }) {
  const variants: Record<string, string> = {
    pending: "text-muted-foreground/50",
    active: "text-primary animate-pulse",
    complete: "text-green-600 dark:text-green-400",
    error: "text-destructive",
  };
  return (
    <span className={cn("text-[10px] font-medium uppercase tracking-wider", variants[status])}>
      {status}
    </span>
  );
}