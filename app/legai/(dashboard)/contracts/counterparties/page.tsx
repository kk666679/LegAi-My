"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { ContractsShell, ContractsHeader, CounterpartyList, type Counterparty } from "@/components/contracts";

export default function CounterpartiesPage() {
  const router = useRouter();
  const list = apiClient.contracts.list.useQuery({ limit: 200 } as any, { staleTime: 60_000 });

  const counterparties = React.useMemo<Counterparty[]>(() => {
    const rows = (((list.data as any)?.contracts ?? []) as any[]);
    const byName = new Map<string, Counterparty>();
    for (const c of rows) {
      const name = (c.counterparty ?? "").trim();
      if (!name) continue;
      const key = name.toLowerCase();
      const existing = byName.get(key);
      if (existing) {
        existing.contractCount = (existing.contractCount ?? 0) + 1;
        existing.totalValue = (existing.totalValue ?? 0) + (Number(c.value) || 0);
      } else {
        byName.set(key, {
          id: key,
          name,
          entityType: "company",
          contractCount: 1,
          totalValue: Number(c.value) || 0,
          currency: c.currency ?? "MYR",
        });
      }
    }
    return [...byName.values()].sort((a, b) => (b.contractCount ?? 0) - (a.contractCount ?? 0));
  }, [list.data]);

  return (
    <ContractsShell header={<ContractsHeader title="Counterparties" description="Organisations and individuals you contract with (derived from contracts)." />}>
      <div className="p-4 lg:p-6">
        <CounterpartyList counterparties={counterparties} onSelect={(c) => router.push(`/legai/contracts?search=${encodeURIComponent(c.name)}`)} />
      </div>
    </ContractsShell>
  );
}
