"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { ContractsShell, ContractsHeader, ContractsAnalytics, type Contract, type ContractStats } from "@/components/contracts";

function mapStatus(s: string): Contract["status"] {
  const m: Record<string, Contract["status"]> = { draft: "draft", review: "pending-approval", negotiation: "in-negotiation", executed: "executed", active: "active", expired: "expired", terminated: "terminated", renewed: "renewed", archived: "archived" };
  return m[s] ?? "draft";
}
function mapType(t: string): Contract["type"] {
  const m: Record<string, Contract["type"]> = { NDA: "nda", SERVICE: "services", SERVICES: "services", EMPLOYMENT: "employment", LEASE: "lease", SALE: "other", LOAN: "loan", PARTNERSHIP: "partnership", MOU: "mou", OTHER: "other" };
  return m[(t ?? "").toUpperCase()] ?? "other";
}
function toContract(c: any): Contract {
  return { id: c.id, name: c.title ?? c.name ?? "Untitled contract", type: mapType(c.contractType ?? c.type ?? "OTHER"), status: mapStatus(c.status ?? "draft"), counterpartyName: c.counterparty ?? undefined, value: c.value ?? undefined, currency: c.currency ?? "MYR", expiresAt: c.expiryDate ?? undefined, effectiveAt: c.effectiveDate ?? undefined, criticalRiskCount: c.riskLevel === "critical" ? 1 : c.riskLevel === "high" ? 1 : 0, createdAt: c.createdAt ?? new Date().toISOString(), updatedAt: c.updatedAt ?? c.createdAt ?? new Date().toISOString() };
}

export default function ContractsAnalyticsPage() {
  const router = useRouter();
  const list = apiClient.contracts.list.useQuery({ limit: 100 } as any, { staleTime: 30_000 });
  const statsQ = apiClient.contracts.stats.useQuery(undefined, { staleTime: 30_000 });
  const expiringQ = apiClient.contracts.getExpiringContracts.useQuery({ withinDays: 90 } as any, { staleTime: 60_000 });

  const contracts = (((list.data as any)?.contracts ?? []) as any[]).map(toContract);
  const s: any = statsQ.data ?? {};
  const by = s.byStatus ?? {};
  const stats: ContractStats = {
    total: s.total ?? contracts.length,
    active: (by.executed ?? 0) + (by.active ?? 0),
    inNegotiation: by.negotiation ?? 0,
    pendingApproval: by.review ?? 0,
    expiring: (((expiringQ.data as any[]) ?? []).length),
    overdueObligations: 0,
    criticalRisks: contracts.filter((c) => (c.criticalRiskCount ?? 0) > 0).length,
    totalValue: contracts.reduce((sum, c) => sum + (c.value ?? 0), 0),
    currency: "MYR",
  };

  const topRisky = contracts.filter((c) => (c.criticalRiskCount ?? 0) > 0 || c.status === "expired").slice(0, 6);
  const expiringSoon = (((expiringQ.data as any[]) ?? []) as any[]).map(toContract).slice(0, 6);

  return (
    <ContractsShell header={<ContractsHeader title="Contract analytics" description="Portfolio-level contract metrics and risk signals." />}>
      <div className="p-4 lg:p-6">
        <ContractsAnalytics stats={stats} topRisky={topRisky} expiringSoon={expiringSoon} onOpenContract={(c) => router.push(`/legai/contracts/${c.id}`)} />
      </div>
    </ContractsShell>
  );
}
