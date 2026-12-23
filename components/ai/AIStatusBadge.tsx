"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { CheckCircle2, AlertCircle, Loader2, Shield, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";

export type AIStatus = "idle" | "thinking" | "streaming" | "ready" | "verified" | "warning" | "error";
export type HITLLevel = 0 | 1 | 2 | 3 | 4 | 5;

interface AIStatusBadgeProps extends React.ComponentProps<typeof Badge> {
  status?: AIStatus;
  hitlLevel?: HITLLevel;
  confidence?: number;
  label?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const STATUS_CONFIG: Record<AIStatus, { icon: React.ReactNode; variant: "default" | "outline" | "secondary" | "destructive" }> = {
  idle: { icon: <Sparkles className="size-3.5" />, variant: "secondary" },
  thinking: { icon: <Loader2 className="size-3.5 animate-spin" />, variant: "outline" },
  streaming: { icon: <Loader2 className="size-3.5 animate-pulse" />, variant: "outline" },
  ready: { icon: <CheckCircle2 className="size-3.5" />, variant: "default" },
  verified: { icon: <Shield className="size-3.5" />, variant: "default" },
  warning: { icon: <AlertCircle className="size-3.5" />, variant: "destructive" },
  error: { icon: <AlertCircle className="size-3.5" />, variant: "destructive" },
};

export function AIStatusBadge({ status = "idle", hitlLevel, confidence, label, size = "md", className, ...props }: AIStatusBadgeProps) {
  const config = STATUS_CONFIG[status];
  const sizeClasses = { sm: "text-[10px] px-2 py-0.5", md: "text-xs px-2.5 py-1", lg: "text-sm px-3 py-1.5" } as const;

  const hitlBadges: Record<HITLLevel, string> = {
    0: "bg-blue-50/60 text-blue-700 border-blue-100 dark:bg-blue-500/10 dark:text-blue-400 dark:border-blue-500/30",
    1: "bg-indigo-50/60 text-indigo-700 border-indigo-100 dark:bg-indigo-500/10 dark:text-indigo-400 dark:border-indigo-500/30",
    2: "bg-amber-50/60 text-amber-700 border-amber-100 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/30",
    3: "bg-orange-50/60 text-orange-700 border-orange-100 dark:bg-orange-500/10 dark:text-orange-400 dark:border-orange-500/30",
    4: "bg-red-50/60 text-red-700 border-red-100 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/30",
    5: "bg-destructive/10 text-destructive border-destructive/20",
  };

  const hitlLabels: Record<HITLLevel, string> = {
    0: "HITL L0 · Read",
    1: "HITL L1 · Recommend",
    2: "HITL L2 · Draft",
    3: "HITL L3 · Execute + Approval",
    4: "HITL L4 · Controlled Auto",
    5: "HITL L5 · Prohibited",
  };

  return (
    <div className={cn("inline-flex flex-wrap items-center gap-2", className)}>
      <Badge variant={config.variant} className={cn("flex items-center gap-1.5 font-medium", sizeClasses[size])} {...props}>
        {config.icon}
        {label ?? status.charAt(0).toUpperCase() + status.slice(1)}
      </Badge>

      {confidence != null && (
        <Badge variant="outline" className={cn("flex items-center gap-1.5 font-medium", sizeClasses[size])}>
          <span className="size-1.5 rounded-full bg-current opacity-60" />
          {confidence}% confidence
        </Badge>
      )}

      {hitlLevel != null && (
        <Badge variant="outline" className={cn("flex items-center gap-1.5 border font-medium", sizeClasses[size], hitlBadges[hitlLevel])}>
          <span className="size-1.5 rounded-full bg-current opacity-60" />
          {hitlLabels[hitlLevel]}
        </Badge>
      )}
    </div>
  );
}
