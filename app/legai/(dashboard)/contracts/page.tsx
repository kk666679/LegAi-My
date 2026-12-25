"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { ContractsShell, ContractsHeader, ContractsNavigation, ContractsToolbar, ContractLibrary, ContractLoading, ContractError, ContractEmpty } from "@/components/contracts";

export default function ContractsPage() {
  const router = useRouter();
  const { data, isLoading, error, refetch } = apiClient.contracts.list.useQuery(undefined as any);
  const items: any[] = (data as any)?.contracts ?? (Array.isArray(data) ? data : []);

  const mapped = items.map((c: any) => ({
    id: c.id ?? c._id ?? String(Math.random()),
    name: c.name ?? c.title ?? "Untitled contract",
    type: (c.type ?? c.contractType ?? "other") as any,
    status: (c.status ?? "draft") as any,
    counterpartyName: c.counterpartyName ?? c.counterparty?.name,
    matterName: c.matterName ?? c.matter?.title,
    expiresAt: c.expiresAt ?? c.expiryDate,
    value: c.value,
    currency: c.currency,
    createdAt: c.createdAt ?? new Date().toISOString(),
    updatedAt: c.updatedAt ?? c.createdAt ?? new Date().toISOString(),
  }));

  return (
    <ContractsShell
      header={<ContractsHeader title="Contracts" description="Contract lifecycle management" />}
      navigation={<ContractsNavigation />}
      toolbar={<ContractsToolbar end={<button className="rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground" onClick={() => router.push("/legai/contracts/new")}>New contract</button>} />}
    >
      {isLoading && <ContractLoading />}
      {error && <ContractError description={(error as Error).message} onRetry={() => refetch()} />}
      {!isLoading && !error && mapped.length === 0 && <ContractEmpty primaryAction={{ label: "New contract", onClick: () => router.push("/legai/contracts/new") }} />}
      {!isLoading && !error && mapped.length > 0 && (
        <ContractLibrary contracts={mapped as any} onOpen={(c: any) => router.push(`/legai/contracts/${c.id}`)} />
      )}
    </ContractsShell>
  );
}
