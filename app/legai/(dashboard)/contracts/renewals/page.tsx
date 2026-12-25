"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { ContractsShell, ContractsHeader, RenewalAlerts, RenewalCalendar, type RenewalAlert } from "@/components/contracts";

export default function ContractRenewalsPage() {
  const router = useRouter();
  const expiringQ = apiClient.contracts.getExpiringContracts.useQuery({ withinDays: 180 } as any, { staleTime: 60_000 });

  const alerts: RenewalAlert[] = (((expiringQ.data as any[]) ?? []) as any[]).map((c: any) => ({
    id: c.id,
    contractId: c.id,
    contractName: c.title ?? c.name ?? "Contract",
    type: c.autoRenew ? "auto" : "notice-required",
    triggerAt: c.expiryDate ?? c.expiresAt ?? new Date().toISOString(),
    noticeDays: c.renewalNoticeDays ?? undefined,
    status: "upcoming" as const,
  }));

  return (
    <ContractsShell header={<ContractsHeader title="Renewals" description="Contracts approaching renewal or expiry." />}>
      <div className="grid gap-6 p-4 lg:grid-cols-2 lg:p-6">
        <section className="space-y-3">
          <h2 className="text-sm font-medium">Renewal alerts</h2>
          <RenewalAlerts alerts={alerts} onSelect={(a) => router.push(`/legai/contracts/${a.contractId}`)} />
        </section>
        <section className="space-y-3">
          <h2 className="text-sm font-medium">Calendar</h2>
          <RenewalCalendar alerts={alerts} />
        </section>
      </div>
    </ContractsShell>
  );
}
