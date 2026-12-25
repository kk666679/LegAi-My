"use client";
import * as React from "react";
import { ContractsShell, ContractsHeader, PlaybookEditor, DEFAULT_PLAYBOOK, type PlaybookRule } from "@/components/contracts";
import { Card } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { CLAUSE_CATEGORY_LABELS } from "@/components/contracts";

export default function PlaybooksPage() {
  const [rules, setRules] = React.useState<PlaybookRule[]>(DEFAULT_PLAYBOOK);
  const [selected, setSelected] = React.useState<string>(rules[0]?.id ?? "");

  const rule = rules.find((r) => r.id === selected) ?? rules[0];

  return (
    <ContractsShell header={<ContractsHeader title="Playbooks" description="Negotiation playbook positions by clause category (local draft; persist via API when available)." />}>
      <div className="grid min-h-0 gap-4 p-4 lg:grid-cols-[280px_minmax(0,1fr)] lg:p-6">
        <Card className="min-h-0">
          <div className="border-b border-border/60 p-3 text-xs font-medium uppercase tracking-wide text-muted-foreground">Rules</div>
          <ScrollArea className="h-[520px]">
            <div className="space-y-1 p-2">
              {rules.map((r) => (
                <Button key={r.id} variant={r.id === selected ? "secondary" : "ghost"} size="sm" className="w-full justify-start" onClick={() => setSelected(r.id)}>
                  {CLAUSE_CATEGORY_LABELS[r.clauseCategory]}
                </Button>
              ))}
            </div>
          </ScrollArea>
        </Card>
        <div className="min-w-0">
          {rule ? <PlaybookEditor rule={rule} onChange={(patch) => setRules((prev) => prev.map((r) => (r.id === rule.id ? { ...r, ...patch } : r)))} /> : <p className="text-sm text-muted-foreground">No rule selected.</p>}
        </div>
      </div>
    </ContractsShell>
  );
}
