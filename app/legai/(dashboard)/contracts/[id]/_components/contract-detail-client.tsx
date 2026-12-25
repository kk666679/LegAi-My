"use client";

import * as React from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { apiClient } from "@/clients";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ContractsShell, ContractWorkspace, ContractOverview, ContractDetailParties, ContractDetailDates, ContractDetailValues, ContractMilestones, ObligationTracker, RiskSummary, RisksList, PlaybookRunner, ContractSummarizer, ContractAnalyzer, ContractAIActions, ContractAIWorkspace, ContractActivityFeed, type Contract, type ContractParty, type ContractValue, type ContractMilestone, type ContractRisk, type ContractObligation, type PlaybookDeviation, type ContractClause, type ContractActivityEvent } from "@/components/contracts";
import { DEFAULT_PLAYBOOK } from "@/components/contracts";
import { toast } from "sonner";

function mapStatus(s: string): Contract["status"] {
  const m: Record<string, Contract["status"]> = {
    draft: "draft", review: "pending-approval", negotiation: "in-negotiation",
    executed: "executed", active: "active", expired: "expired", terminated: "terminated", renewed: "renewed", archived: "archived",
  };
  return m[s] ?? "draft";
}
function mapType(t: string): Contract["type"] {
  const m: Record<string, Contract["type"]> = { NDA: "nda", SERVICE: "services", SERVICES: "services", EMPLOYMENT: "employment", LEASE: "lease", SALE: "other", LOAN: "loan", PARTNERSHIP: "partnership", MOU: "mou", OTHER: "other" };
  return m[(t ?? "").toUpperCase()] ?? "other";
}

function toContract(c: any): Contract {
  return {
    id: c.id,
    name: c.title ?? c.name ?? "Untitled contract",
    type: mapType(c.contractType ?? c.type ?? "OTHER"),
    status: mapStatus(c.status ?? "draft"),
    counterpartyName: c.counterparty ?? undefined,
    matterId: c.matterId ?? undefined,
    matterName: c.matter?.title ?? undefined,
    jurisdiction: c.jurisdiction ?? undefined,
    governingLaw: c.governingLaw ?? undefined,
    effectiveAt: c.effectiveDate ?? undefined,
    expiresAt: c.expiryDate ?? undefined,
    renewalType: c.autoRenew ? "auto" : c.renewalNoticeDays ? "notice-required" : undefined,
    noticeDays: c.renewalNoticeDays ?? undefined,
    value: c.value ?? undefined,
    currency: c.currency ?? "MYR",
    aiSummary: c.aiSummary ?? undefined,
    tags: [],
    createdAt: c.createdAt ?? new Date().toISOString(),
    updatedAt: c.updatedAt ?? c.createdAt ?? new Date().toISOString(),
  };
}

export function ContractDetailClient() {
  const params = useParams();
  const searchParams = useSearchParams();
  const id = params.id as string;
  const tabParam = searchParams.get("tab") ?? "overview";

  const contractQ = apiClient.contracts.getById.useQuery(id, { staleTime: 30_000 } as any);
  const analyzeMutation = apiClient.contracts.analyzeWithAI.useMutation();
  const [analysis, setAnalysis] = React.useState<any>(null);

  if (contractQ.isLoading) {
    return <ContractsShell><div className="p-6 space-y-4"><Skeleton className="h-8 w-64" /><Skeleton className="h-64 w-full" /></div></ContractsShell>;
  }
  if (contractQ.isError || !contractQ.data) {
    return (
      <ContractsShell>
        <div className="p-6 text-center py-12">
          <h2 className="text-xl font-semibold">Contract not found</h2>
          <p className="mt-2 text-sm text-muted-foreground">The contract doesn&apos;t exist or you don&apos;t have access.</p>
          <Button asChild className="mt-4" variant="outline"><Link href="/legai/contracts">Back to contracts</Link></Button>
        </div>
      </ContractsShell>
    );
  }

  const raw: any = contractQ.data;
  const c = toContract(raw);
  const parties: ContractParty[] = [
    ...(raw.client?.name ? [{ id: raw.clientId ?? "client", name: raw.client.name, role: "client" as const, entityType: "company" as const }] : []),
    ...(raw.counterparty ? [{ id: "counterparty", name: raw.counterparty, role: "counterparty" as const, entityType: "company" as const }] : []),
  ];

  const values: ContractValue[] = typeof raw.value === "number"
    ? [{ id: "v1", label: "Contract value", amount: raw.value, currency: raw.currency ?? "MYR", kind: "contract-value" }]
    : [];

  const milestones: ContractMilestone[] = [
    ...(raw.effectiveDate ? [{ id: "m-eff", contractId: id, label: "Effective date", date: raw.effectiveDate, kind: "effective" as const, completed: true }] : []),
    ...(raw.expiryDate ? [{ id: "m-exp", contractId: id, label: "Expiry date", date: raw.expiryDate, kind: "expiry" as const, completed: false }] : []),
  ];

  const obligations: ContractObligation[] = Array.isArray(raw.obligations) ? raw.obligations.map((o: any, i: number) => ({
    id: o.id ?? `obl-${i}`,
    contractId: id,
    partyId: "counterparty",
    partyName: raw.counterparty ?? "Counterparty",
    description: o.description ?? o.title ?? String(o),
    status: (o.status ?? "pending") as ContractObligation["status"],
    dueAt: o.dueDate ?? o.dueAt ?? undefined,
  })) : [];

  const risks: ContractRisk[] = analysis?.risks ?? (raw.riskLevel ? [{
    id: "risk-1",
    contractId: id,
    title: `Overall contract risk: ${raw.riskLevel}`,
    description: raw.aiSummary ?? "Risk identified during analysis.",
    category: "legal" as const,
    severity: (raw.riskLevel ?? "medium") as ContractRisk["severity"],
    likelihood: "possible" as const,
    impact: "moderate" as const,
  }] : []);

  const clauses: ContractClause[] = analysis?.clauses ?? [];
  const deviations: PlaybookDeviation[] = analysis?.deviations ?? [];
  const activity: ContractActivityEvent[] = (raw.activities ?? []).map((a: any) => ({
    id: a.id,
    contractId: id,
    kind: (a.kind ?? "updated") as ContractActivityEvent["kind"],
    actorName: a.actorName ?? undefined,
    timestamp: a.createdAt ?? new Date().toISOString(),
    message: a.message ?? a.title ?? undefined,
  }));

  const runAnalysis = async () => {
    try {
      const res = await analyzeMutation.mutateAsync({ contractId: id, analysisType: "full" } as any);
      setAnalysis(res);
      toast.success("Analysis queued/completed");
    } catch (e: any) {
      toast.error(e?.message ?? "Analysis failed");
    }
  };

  return (
    <ContractsShell>
      <ContractWorkspace
        contract={c}
        defaultTab={tabParam}
        headerActions={
          <Button variant="outline" size="sm" onClick={runAnalysis} disabled={analyzeMutation.isPending}>
            {analyzeMutation.isPending ? "Analysing..." : "Analyse with AI"}
          </Button>
        }
        breadcrumbs={<Link href="/legai/contracts" className="hover:underline">Contracts</Link>}
        contextPanel={
          <div className="space-y-4">
            <ContractDetailDates effectiveAt={raw.effectiveDate} expiresAt={raw.expiryDate} noticeDays={raw.renewalNoticeDays} />
            <ContractDetailValues values={values} />
            {raw.riskLevel ? <RiskSummary risks={risks} /> : <p className="text-xs text-muted-foreground">No risk analysis yet.</p>}
          </div>
        }
        tabs={[
          {
            id: "overview",
            label: "Overview",
            content: (
              <div className="space-y-4">
                <ContractOverview contract={c} aiSummary={raw.aiSummary ?? analysis?.summary} />
                <ContractDetailParties parties={parties} />
                <ContractMilestones milestones={milestones} />
                {raw.content ? <Card className="p-4"><p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">Content</p><pre className="whitespace-pre-wrap text-sm">{raw.content}</pre></Card> : null}
              </div>
            ),
          },
          {
            id: "obligations",
            label: "Obligations",
            count: obligations.length,
            content: obligations.length ? <ObligationTracker obligations={obligations} /> : <p className="text-sm text-muted-foreground">No obligations extracted yet. Run AI analysis to extract obligations.</p>,
          },
          {
            id: "risks",
            label: "Risks",
            count: risks.length,
            content: risks.length ? <div className="space-y-4"><RiskSummary risks={risks} /><RisksList risks={risks} /></div> : <p className="text-sm text-muted-foreground">No risk analysis available. Run AI analysis to assess contract risks.</p>,
          },
          {
            id: "playbook",
            label: "Playbook",
            content: <PlaybookRunner clauses={clauses} deviations={deviations} rules={DEFAULT_PLAYBOOK} running={analyzeMutation.isPending} onRun={runAnalysis} />,
          },
          {
            id: "versions",
            label: "Versions",
            content: (
              <Card className="p-4">
                <p className="text-sm font-medium">Current version (v{raw.version ?? 1})</p>
                <p className="mt-1 text-xs text-muted-foreground">Updated {raw.updatedAt ? new Date(raw.updatedAt).toLocaleString() : "—"}</p>
                <p className="mt-3 text-xs text-muted-foreground">Version history will appear here when version snapshots are available.</p>
              </Card>
            ),
          },
          {
            id: "ai",
            label: "AI",
            content: (
              <ContractAIWorkspace
                insightsSlot={<ContractSummarizer summary={analysis?.summary ?? raw.aiSummary} keyPoints={analysis?.keyPoints ?? []} />}
                clausesSlot={analysis ? <ContractAnalyzer risks={risks} obligations={obligations} clauses={clauses} running={analyzeMutation.isPending} progress={analysis?.progress} onRun={runAnalysis} /> : <div className="space-y-3"><p className="text-sm text-muted-foreground">Run AI analysis to extract obligations, risks, and playbook deviations.</p><Button onClick={runAnalysis} disabled={analyzeMutation.isPending}>{analyzeMutation.isPending ? "Analysing..." : "Run analysis"}</Button></div>}
                assistantSlot={<div className="space-y-3"><p className="text-sm text-muted-foreground">Use quick actions to analyze this contract.</p><ContractAIActions onAction={() => runAnalysis()} /></div>}
              />
            ),
          },
          {
            id: "activity",
            label: "Activity",
            content: activity.length ? <ContractActivityFeed events={activity} /> : <p className="text-sm text-muted-foreground">No activity recorded yet.</p>,
          },
        ]}
      />
    </ContractsShell>
  );
}
