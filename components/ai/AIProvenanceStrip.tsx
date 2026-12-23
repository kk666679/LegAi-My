"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { FileText, Clock, User, Bot, Shield, Link as LinkIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

export interface ProvenanceEntry {
  actor: "user" | "ai" | "system" | "human";
  action: string;
  timestamp: string | Date;
  model?: string;
  tool?: string;
  dataClass?: "public" | "internal" | "confidential" | "privileged";
  verified?: boolean;
  hitlLevel?: number;
  metadata?: Record<string, string>;
}

const ACTOR_CONFIG: Record<string, { icon: React.ReactNode; color: string }> = {
  user: { icon: <User className="size-3.5" />, color: "text-primary" },
  ai: { icon: <Bot className="size-3.5" />, color: "text-accent" },
  system: { icon: <Clock className="size-3.5" />, color: "text-muted-foreground" },
  human: { icon: <Shield className="size-3.5" />, color: "text-green-600 dark:text-green-400" },
};

interface AIProvenanceStripProps {
  entries: ProvenanceEntry[];
  variant?: "compact" | "detailed";
  className?: string;
}

export function AIProvenanceStrip({
  entries,
  variant = "compact",
  className,
}: AIProvenanceStripProps) {
  if (!entries.length) return null;

  const baseClasses = cn(
    "flex flex-col gap-1.5 rounded-lg border border-border/50 bg-muted/30 p-3",
    className
  );

  return (
    <div className={baseClasses}>
      {entries.map((entry, index) => {
        const config = ACTOR_CONFIG[entry.actor];
        const ts = entry.timestamp instanceof Date ? entry.timestamp.toLocaleString() : entry.timestamp;
        return (
          <div
            key={entry.action + index}
            className={cn(
              "flex items-center gap-2.5",
              variant === "detailed" && "py-2"
            )}
          >
            <div className="flex size-7 items-center justify-center rounded-full bg-black/10 text-xs">
              {config.icon}
            </div>
            <div className="flex flex-col gap-0.5 min-w-0">
              <div className="flex items-center gap-1.5">
                <span className={cn("text-xs font-semibold leading-none", config.color)}>
                  {entry.actor.charAt(0).toUpperCase() + entry.actor.slice(1)}
                </span>
                {entry.hitlLevel != null && (
                  <Badge variant="outline" className="text-[10px] px-1.5 py-0.5 border">
                    HITL L{entry.hitlLevel}
                  </Badge>
                )}
                {entry.dataClass && (
                  <Badge variant="outline" className="text-[10px] px-1.5 py-0.5 border border-dashed">
                    {entry.dataClass}
                  </Badge>
                )}
              </div>
              <p className="text-xs text-foreground truncate">{entry.action}</p>
              <p className="text-[10px] text-muted-foreground">{ts}</p>
              {entry.model && (
                <p className="text-[10px] text-muted-foreground/70">
                  {entry.model}{entry.tool ? ` · ${entry.tool}` : ""}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export interface ProvenanceSummaryProps {
  totalActions: number;
  verifiedActions: number;
  humanApprovals: number;
  aiActions: number;
  className?: string;
}

export function ProvenanceSummary({
  totalActions,
  verifiedActions,
  humanApprovals,
  aiActions,
  className,
}: ProvenanceSummaryProps) {
  const verifiedPct = totalActions ? Math.round((verifiedActions / totalActions) * 100) : 0;

  return (
    <div
      className={cn(
        "grid grid-cols-2 gap-3 text-xs",
        className
      )}
    >
      <div className="flex flex-col gap-1">
        <span className="text-muted-foreground">Actions</span>
        <span className="font-semibold text-foreground">{totalActions}</span>
      </div>
      <div className="flex flex-col gap-1">
        <span className="text-muted-foreground">Verified</span>
        <span className={cn("font-semibold", verifiedPct >= 80 ? "text-green-600 dark:text-green-400" : "text-foreground")}>
          {verifiedPct}%
        </span>
      </div>
      <div className="flex flex-col gap-1">
        <span className="text-muted-foreground">AI actions</span>
        <span className="font-semibold text-foreground">{aiActions}</span>
      </div>
      <div className="flex flex-col gap-1">
        <span className="text-muted-foreground">Human approvals</span>
        <span className="font-semibold text-foreground">{humanApprovals}</span>
      </div>
    </div>
  );
}