"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { FileText, Clock, User, Bot, Shield } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { AIProvenanceStrip, type ProvenanceEntry } from "@/components/ai/AIProvenanceStrip";

interface AIAuditTrailProps {
  entries: ProvenanceEntry[];
  className?: string;
}

export function AIAuditTrail({ entries, className }: AIAuditTrailProps) {
  return (
    <div className={cn("flex flex-col gap-4 w-full", className)}>
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="flex flex-col gap-1">
          <h3 className="font-heading font-semibold text-lg text-foreground">
            Immutable Audit Trail
          </h3>
          <p className="text-sm text-muted-foreground">
            Every AI action is hashed, timestamped, and attributable.
          </p>
        </div>
        <div className="flex items-end gap-2">
          <span className="text-xs font-medium text-muted-foreground">
            {entries.length} actions logged
          </span>
        </div>
      </div>

      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-20">Actor</TableHead>
                  <TableHead>Action</TableHead>
                  <TableHead className="w-40">Timestamp</TableHead>
                  <TableHead className="w-32">Model / Tool</TableHead>
                  <TableHead className="w-24">Data Class</TableHead>
                  <TableHead className="w-20">Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {entries.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} className="h-24 flex items-center justify-center text-muted-foreground">
                      No audit entries yet.
                    </TableCell>
                  </TableRow>
                ) : (
                  entries.map((entry, i) => (
                    <TableRow key={entry.action + i} className="hover:bg-muted/30 transition-colors">
                      <TableCell className="flex items-center gap-2">
                        {entry.actor === "user" && <User className="size-3.5 text-primary" />}
                        {entry.actor === "ai" && <Bot className="size-3.5 text-accent" />}
                        {entry.actor === "system" && <Clock className="size-3.5 text-muted-foreground" />}
                        {entry.actor === "human" && <Shield className="size-3.5 text-green-600 dark:text-green-400" />}
                        <span className="text-xs font-medium text-foreground capitalize">{entry.actor}</span>
                      </TableCell>
                      <TableCell className="text-sm text-foreground truncate max-w-[200px]">
                        {entry.action}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground font-mono">
                        {entry.timestamp instanceof Date ? entry.timestamp.toLocaleString() : entry.timestamp}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground font-mono">
                        {entry.model ?? "—"}{entry.tool ? ` · ${entry.tool}` : ""}
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline" className="text-[10px] border-dashed">
                          {entry.dataClass ?? "—"}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={entry.verified ? "default" : "outline"}
                          
                          className="text-[10px]"
                        >
                          {entry.verified ? "Verified" : "Unverified"}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      <AIProvenanceStrip entries={entries} variant="compact" />
    </div>
  );
}
