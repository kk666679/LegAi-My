"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { ContractsShell, ContractsHeader, ContractList, type Contract } from "@/components/contracts";

function mapStatus(s: string): Contract["status"] {
  const m: Record<string, Contract["status"]> = { draft: "draft", review: "pending-approval", negotiation: "in-negotiation", executed: "executed", active: "active", expired: "expired", terminated: "terminated" };
  return m[s] ?? "draft";
}
function mapType(t: string): Contract["type"] {
  const m: Record<string, Contract["type"]> = { NDA: "nda", SERVICE: "services", SERVICES: "services", EMPLOYMENT: "employment", LEASE: "lease", SALE: "other", LOAN: "loan", PARTNERSHIP: "partnership", MOU: "mou", OTHER: "other" };
  return m[(t ?? "").toUpperCase()] ?? "other";
}

export default function ContractApprovalsPage() {
  const router = useRouter();
  const list = apiClient.contracts.list.useQuery({ status: "review" as any, limit: 100 } as any, { staleTime: 30_000 });
  const contracts: Contract[] = (((list.data as any)?.contracts ?? []) as any[]).map((c: any) => ({
    id: c.id, name: c.title ?? "Untitled contract", type: mapType(c.contractType), status: mapStatus(c.status),
    counterpartyName: c.counterparty ?? undefined, value: c.value ?? undefined, currency: c.currency ?? "MYR",
    updatedAt: c.updatedAt ?? c.createdAt ?? new Date().toISOString(), createdAt: c.createdAt ?? new Date().toISOString(),
  }));

  return (
    <ContractsShell header={<ContractsHeader title="Approvals" description="Contracts pending review/approval." />}>
      <div className="p-4 lg:p-6 space-y-3">
        <ContractList contracts={contracts} onOpen={(c) => router.push(`/legai/contracts/${c.id}`)} />
        {!list.isLoading && contracts.length === 0 ? <p className="text-sm text-muted-foreground">No contracts pending approval.</p> : null}
      </div>
    </ContractsShell>
  );
}
