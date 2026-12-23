"use client";
import * as React from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Plus, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/clients";
import {
  ContractsProvider,
  ContractsOverview,
  ContractLibrary,
  ContractSearch,
  ContractsHeader,
  ContractsShell,
  type Contract,
  type ContractFilters,
  type ContractViewMode,
  type ContractSort,
  type ContractStats,
  type RenewalAlert,
} from "@/components/contracts";

function mapStatus(s: string): Contract["status"] {
  const m: Record<string, Contract["status"]> = {
    draft: "draft",
    review: "pending-approval",
    negotiation: "in-negotiation",
    executed: "executed",
    active: "active",
    expired: "expired",
    terminated: "terminated",
    renewed: "renewed",
    archived: "archived",
  };
  return m[s] ?? "draft";
}

function mapType(t: string): Contract["type"] {
  const m: Record<string, Contract["type"]> = {
    NDA: "nda",
    SERVICE: "services",
    SERVICES: "services",
    EMPLOYMENT: "employment",
    LEASE: "lease",
    SALE: "other",
    LOAN: "loan",
    PARTNERSHIP: "partnership",
    MOU: "mou",
    OTHER: "other",
  };
  return m[(t ?? "").toUpperCase()] ?? "other";
}

function toContract(c: any): Contract {
  return {
    id: c.id,
    name: c.title ?? c.name ?? "Untitled contract",
    type: mapType(c.contractType ?? c.type ?? "OTHER"),
    status: mapStatus(c.status ?? "draft"),
    counterpartyId: c.counterpartyId ?? undefined,
    counterpartyName: c.counterparty ?? c.counterpartyName ?? undefined,
    matterId: c.matterId ?? undefined,
    matterName: c.matter?.title ?? c.matterName ?? undefined,
    ownerId: c.ownerId ?? undefined,
    ownerName: c.owner?.name ?? undefined,
    jurisdiction: c.jurisdiction ?? undefined,
    governingLaw: c.governingLaw ?? undefined,
    effectiveAt: c.effectiveDate ?? c.effectiveAt ?? undefined,
    expiresAt: c.expiryDate ?? c.expiresAt ?? undefined,
    renewalType: c.autoRenew ? "auto" : c.renewalNoticeDays ? "notice-required" : undefined,
    noticeDays: c.renewalNoticeDays ?? undefined,
    value: c.value ?? undefined,
    currency: c.currency ?? "MYR",
    tags: [],
    createdAt: c.createdAt ?? new Date().toISOString(),
    updatedAt: c.updatedAt ?? c.createdAt ?? new Date().toISOString(),
  };
}

export function ContractsListClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [view, setView] = React.useState<ContractViewMode>("grid");
  const [filters, setFilters] = React.useState<ContractFilters>(() => {
    const q = searchParams.get("search") ?? searchParams.get("q") ?? undefined;
    return q ? { query: q } : {};
  });
  const [sort, setSort] = React.useState<ContractSort>({ key: "updatedAt", direction: "desc" });

  const statusToApi: Record<string, string> = {
    draft: "draft",
    "pending-approval": "review",
    "in-negotiation": "negotiation",
    executed: "executed",
    active: "executed",
    expired: "expired",
    terminated: "terminated",
  };
  const selectedStatus = filters.status?.[0] ?? searchParams.get("status") ?? undefined;
  const apiStatus = selectedStatus ? (statusToApi[selectedStatus] ?? selectedStatus) : undefined;

  const list = apiClient.contracts.list.useQuery(
    {
      search: filters.query || undefined,
      status: apiStatus as any,
      limit: 50,
    } as any,
    { staleTime: 10_000 },
  );
  const statsQ = apiClient.contracts.stats.useQuery(undefined, { staleTime: 30_000 });
  const expiringQ = apiClient.contracts.getExpiringContracts.useQuery({ withinDays: 90 } as any, { staleTime: 60_000 });

  const contracts = React.useMemo(() => (((list.data as any)?.contracts ?? []) as any[]).map(toContract), [list.data]);

  const filtered = React.useMemo(() => {
    const q = (filters.query ?? "").toLowerCase();
    return contracts.filter((c) => {
      if (q && !`${c.name} ${c.counterpartyName ?? ""} ${c.matterName ?? ""}`.toLowerCase().includes(q)) return false;
      if (filters.status?.length && !filters.status.includes(c.status)) return false;
      if (filters.type?.length && !filters.type.includes(c.type)) return false;
      return true;
    });
  }, [contracts, filters]);

  const stats: ContractStats = React.useMemo(() => {
    const s: any = statsQ.data ?? {};
    const by = s.byStatus ?? {};
    return {
      total: s.total ?? contracts.length,
      active: (by.executed ?? 0) + (by.active ?? 0),
      inNegotiation: by.negotiation ?? 0,
      pendingApproval: by.review ?? 0,
      expiring: ((expiringQ.data as any[]) ?? []).length,
      overdueObligations: 0,
      criticalRisks: 0,
      totalValue: 0,
      currency: "MYR",
    };
  }, [statsQ.data, contracts.length, expiringQ.data]);

  const expiring: RenewalAlert[] = React.useMemo(() => {
    const rows = ((expiringQ.data as any[]) ?? []);
    return rows.map((c: any) => ({
      id: c.id,
      contractId: c.id,
      contractName: c.title ?? c.name ?? "Contract",
      type: c.autoRenew ? "auto" : "notice-required",
      triggerAt: c.expiryDate ?? c.expiresAt ?? new Date().toISOString(),
      noticeDays: c.renewalNoticeDays ?? undefined,
      status: "upcoming" as const,
    }));
  }, [expiringQ.data]);

  return (
    <ContractsProvider contracts={contracts} initialFilters={filters} initialSort={sort}>
      <ContractsShell
        header={
          <ContractsHeader
            title="Contracts"
            description="Track contracts from intake through renewal."
            actions={
              <div className="flex items-center gap-2">
                <Button size="sm" variant="outline" className="gap-1.5" onClick={() => router.push("/legai/contracts/new")}>
                  <Upload className="size-3.5" />Import
                </Button>
                <Button size="sm" className="gap-1.5" onClick={() => router.push("/legai/contracts/new")}>
                  <Plus className="size-3.5" />New contract
                </Button>
              </div>
            }
          />
        }
      >
        <div className="space-y-6 p-4 lg:p-6">
          <ContractsOverview
            stats={stats}
            recent={filtered.slice(0, 6)}
            expiring={expiring}
            onNew={() => router.push("/legai/contracts/new")}
            onUpload={() => router.push("/legai/contracts/new")}
            onTemplates={() => router.push("/legai/contracts/templates")}
            onPlaybooks={() => router.push("/legai/contracts/playbooks")}
            onClauseLibrary={() => router.push("/legai/contracts/clauses")}
            onRunAnalysis={() => router.push("/legai/contracts/analytics")}
            onRenewals={() => router.push("/legai/contracts/renewals")}
            onOpenContract={(c) => router.push(`/legai/contracts/${c.id}`)}
            onViewAll={() => router.push("/legai/contracts")}
          />
          <ContractSearch
            filters={filters}
            sort={sort}
            onFiltersChange={(n) => {
              setFilters((f) => ({ ...f, ...n }));
              if ("query" in n) {
                const params = new URLSearchParams(searchParams.toString());
                if (n.query) params.set("search", n.query); else params.delete("search");
                router.replace(`/legai/contracts${params.toString() ? `?${params.toString()}` : ""}`);
              }
            }}
            onReset={() => { setFilters({}); router.push("/legai/contracts"); }}
            onSortChange={setSort}
          />
          <ContractLibrary
            contracts={filtered}
            loading={list.isLoading}
            view={view}
            onViewChange={setView}
            sort={sort}
            onSortChange={(key) => setSort((s) => ({ ...s, key }))}
            onOpen={(c) => router.push(`/legai/contracts/${c.id}`)}
            emptyAction={{ label: "Create contract", onClick: () => router.push("/legai/contracts/new") }}
          />
          {list.isError ? (
            <p className="text-xs text-destructive" role="alert">{(list.error as Error)?.message ?? "Failed to load contracts."}</p>
          ) : null}
        </div>
      </ContractsShell>
    </ContractsProvider>
  );
}
