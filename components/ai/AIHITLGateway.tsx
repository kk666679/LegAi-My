"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ShieldCheck, UserCheck, Clock } from "lucide-react";
import { AIStatusBadge, type HITLLevel } from "@/components/ai/AIStatusBadge";
import { AIOrb } from "@/components/ai/AIOrb";

export type HITLActionStatus = "pending" | "approved" | "rejected" | "escalated" | "expired";

interface HITLAction {
  id: string;
  title: string;
  description: string;
  hitlLevel: HITLLevel;
  status: HITLActionStatus;
  actor?: string;
  requestedAt?: Date;
  decidedAt?: Date;
  rationale?: string;
  dataClass?: "public" | "internal" | "confidential" | "privileged";
}

interface AIHITLGatewayProps {
  actions: HITLAction[];
  onApprove?: (id: string, rationale?: string) => void;
  onReject?: (id: string, rationale?: string) => void;
  className?: string;
}

export function AIHITLGateway({
  actions,
  onApprove,
  onReject,
  className,
}: AIHITLGatewayProps) {
  const pendingCount = actions.filter((a) => a.status === "pending").length;

  return (
    <div className={cn("flex flex-col gap-4 w-full", className)}>
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="flex flex-col gap-1">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="size-4 text-primary" />
              Human-in-the-Loop Gateway
            </CardTitle>
          </CardHeader>
          <p className="text-sm text-muted-foreground">
            Review and approve AI actions requiring human oversight.
          </p>
        </div>
        <Badge variant={pendingCount > 0 ? "destructive" : "secondary"} className="text-xs font-semibold">
          {pendingCount} pending
        </Badge>
      </div>

      <Card>
        <CardContent className="p-0">
          {actions.length === 0 ? (
            <div className="p-8 flex flex-col items-center justify-center text-center">
              <AIOrb variant="default" size="lg" label="No pending actions" />
              <p className="mt-4 text-sm text-muted-foreground">
                No actions requiring human approval at this time.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border">
              {actions.map((action) => {
                const isPending = action.status === "pending";
                return (
                  <div key={action.id} className="p-4 hover:bg-muted/30 transition-colors">
                    <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
                      <div className="flex flex-col gap-1">
                        <div className="flex items-center gap-2">
                          <h4 className="font-medium text-sm text-foreground">{action.title}</h4>
                          <Badge variant="outline" className="text-[10px] px-2 py-0.5">
                            HITL L{action.hitlLevel}
                          </Badge>
                          {action.dataClass && (
                            <Badge variant="outline" className="text-[10px] px-2 py-0.5 border-dashed">
                              {action.dataClass}
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground">{action.description}</p>
                        {action.actor && (
                          <p className="text-xs text-muted-foreground/70">
                            {action.actor} · {action.requestedAt?.toLocaleDateString()}
                          </p>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="text-xs font-medium">
                          {action.status.charAt(0).toUpperCase() + action.status.slice(1)}
                        </Badge>
                        {isPending && (
                          <div className="flex gap-1">
                            <Button
                              size="sm"
                              onClick={() => onApprove?.(action.id)}
                              className="flex items-center gap-1 bg-green-600 hover:bg-green-700 text-green-50 px-2 py-1.5 text-xs rounded-md"
                            >
                              <UserCheck className="size-3.5" /> Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="destructive"
                              onClick={() => onReject?.(action.id)}
                              className="px-2 py-1.5 text-xs rounded-md"
                            >
                              Reject
                            </Button>
                          </div>
                        )}
                        {!isPending && action.decidedAt && (
                          <span className="text-xs text-muted-foreground">
                            Decided {action.decidedAt.toLocaleDateString()}
                          </span>
                        )}
                      </div>
                    </div>
                    {action.rationale && (
                      <div className="mt-3 pt-3 border-t border-border/50">
                        <p className="text-xs text-muted-foreground/80 italic">
                          "{action.rationale}"
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}