"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Scale, Bot, Sparkles, Loader2, Scale as ScaleIcon } from "lucide-react";
import { AIStatusBadge } from "@/components/ai/AIStatusBadge";
import { AIOrb } from "@/components/ai/AIOrb";

export type DebateRole = "plaintiff" | "defendant" | "adjudicator";

export interface DebateRound {
  round: number;
  status: "pending" | "active" | "complete";
  plaintiffArg?: string;
  defendantArg?: string;
  adjudicatorNote?: string;
  confidence?: number;
}

interface AIDebateVisualizerProps {
  rounds: DebateRound[];
  currentRound?: number;
  isActive?: boolean;
  className?: string;
}

const ROLE_CONFIG: Record<DebateRole, { label: string; color: string; icon: React.ReactNode }> = {
  plaintiff: { label: "Plaintiff", color: "text-blue-600 dark:text-blue-400", icon: <ScaleIcon className="size-4" /> },
  defendant: { label: "Defendant", color: "text-red-600 dark:text-red-400", icon: <ScaleIcon className="size-4" /> },
  adjudicator: { label: "Adjudicator", color: "text-indigo-600 dark:text-indigo-400", icon: <Bot className="size-4" /> },
};

export function AIDebateVisualizer({
  rounds,
  currentRound = 0,
  isActive = false,
  className,
}: AIDebateVisualizerProps) {
  return (
    <div className={cn("flex flex-col gap-4 w-full", className)}>
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="flex flex-col gap-1">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Scale className="size-4 text-primary" />
              Multi-Agent Debate
            </CardTitle>
          </CardHeader>
          <p className="text-sm text-muted-foreground">
            Adversarial argument simulation: Plaintiff, Defendant, Adjudicator.
          </p>
        </div>
        <AIStatusBadge
          status={isActive ? "streaming" : "ready"}
          size="sm"
        />
      </div>

      <Card>
        <CardContent className="p-4">
          <div className="grid gap-4 md:grid-cols-1 lg:grid-cols-3">
            {rounds.map((round) => {
              const isCurrent = round.round === currentRound;
              const isComplete = round.status === "complete";
              return (
                <div key={round.round} className="flex flex-col gap-3">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className="text-xs font-medium">
                      Round {round.round}
                    </Badge>
                    <Badge
                      variant={isComplete ? "secondary" : "outline"}
                      className={cn("text-xs", isCurrent ? "bg-primary text-primary-foreground" : "")}
                    >
                      {round.status.charAt(0).toUpperCase() + round.status.slice(1)}
                    </Badge>
                  </div>
                  <div className="flex flex-col gap-2">
                    {round.plaintiffArg && (
                      <DebateArgument role="plaintiff" text={round.plaintiffArg} confidence={round.confidence} />
                    )}
                    {round.defendantArg && (
                      <DebateArgument role="defendant" text={round.defendantArg} confidence={round.confidence} />
                    )}
                    {round.adjudicatorNote && (
                      <DebateArgument role="adjudicator" text={round.adjudicatorNote} confidence={round.confidence} />
                    )}
                  </div>
                  {isCurrent && isActive && (
                    <div className="mt-2 flex items-center gap-2">
                      <AIOrb variant="drift" size="sm" active label="Deliberating" />
                      <span className="text-xs text-muted-foreground">Agent deliberating…</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function DebateArgument({ role, text, confidence }: { role: DebateRole; text: string; confidence?: number }) {
  const config = ROLE_CONFIG[role];
  return (
    <div className={cn(
      "flex flex-col gap-1.5 rounded-lg border border-border/50 bg-card p-3",
      role === "adjudicator" && "bg-indigo/5 border-indigo/20"
    )}>
      <div className="flex items-center gap-2">
        <div className={cn("flex size-6 items-center justify-center rounded-full text-[10px] font-bold", config.color === "text-blue-600 dark:text-blue-400" ? "bg-blue-500/10 text-blue-600 dark:bg-blue-500/20 dark:text-blue-400" : config.color === "text-red-600 dark:text-red-400" ? "bg-red-500/10 text-red-600 dark:bg-red-500/20 dark:text-red-400" : "bg-indigo-500/10 text-indigo-600 dark:bg-indigo-500/20 dark:text-indigo-400")}>
          {config.icon}
        </div>
        <span className={cn("text-xs font-semibold uppercase tracking-wider", config.color)}>
          {config.label}
        </span>
      </div>
      <p className="text-sm text-foreground/90 leading-relaxed">{text}</p>
      {confidence != null && (
        <div className="h-1 w-full overflow-hidden rounded-full bg-muted">
          <div className="h-full bg-current transition-all duration-500" style={{ width: `${confidence}%`, opacity: 0.6 }} />
        </div>
      )}
    </div>
  );
}