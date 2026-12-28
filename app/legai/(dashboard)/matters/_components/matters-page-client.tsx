"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Plus, Upload, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CreateMatterDialog } from "@/components/lawmate/CreateMatterDialog";
import { useTranslation } from "@/i18n/hooks/use-translation";
import {
  MatterLibrary,
  MatterSearch,
  MattersHeader,
  MattersOverview,
  MattersProvider,
  MattersShell,
  useMattersList,
  type Matter,
  type MatterFilters,
  type MatterSort,
  type MatterViewMode,
} from "@/components/matters";

function parseFilters(sp: URLSearchParams): MatterFilters {
  const status = sp.get("status");
  const priority = sp.get("priority");
  const matterType = sp.get("matterType");
  const assignedTo = sp.get("assignedTo");
  const search = sp.get("search");
  return {
    ...(status ? { status: [status as never] } : {}),
    ...(priority ? { priority: [priority as never] } : {}),
    ...(matterType ? { practiceArea: [matterType] } : {}),
    ...(search ? { query: search } : {}),
    ...(assignedTo ? { query: search ?? undefined } : {}),
  };
}

export function MattersPageClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { t } = useTranslation("matters");
  const [createOpen, setCreateOpen] = React.useState(false);
  const [view, setView] = React.useState<MatterViewMode>("grid");
  const [filters, setFilters] = React.useState<MatterFilters>(() => parseFilters(new URLSearchParams(searchParams.toString())));
  const [sort, setSort] = React.useState<MatterSort>({ key: "updatedAt", direction: "desc" });

  React.useEffect(() => {
    setFilters(parseFilters(new URLSearchParams(searchParams.toString())));
  }, [searchParams]);

  const scope = searchParams.get("assignedTo") === "me" ? "mine" : "all";
  const { matters, stats, deadlines, tasks, loading, error, reload } = useMattersList({ filters, sort, scope });

  const updateUrl = (next: Partial<MatterFilters>) => {
    const params = new URLSearchParams(searchParams.toString());
    const set = (key: string, val?: string) => {
      if (!val) params.delete(key);
      else params.set(key, val);
    };
    if ("status" in next) set("status", next.status?.[0]);
    if ("priority" in next) set("priority", next.priority?.[0]);
    if ("practiceArea" in next) set("matterType", next.practiceArea?.[0]);
    if ("query" in next) set("search", next.query);
    params.delete("cursor");
    router.push(`/legai/matters${params.toString() ? `?${params.toString()}` : ""}`);
  };

  const hasActiveFilters = !!(filters.status?.length || filters.priority?.length || filters.practiceArea?.length || filters.query);

  const openMatter = (m: Matter) => router.push(`/legai/matters/${m.id}`);

  return (
    <MattersProvider matters={matters} initialFilters={filters} initialSort={sort}>
      <MattersShell
        header={
          <MattersHeader
            title={t("title")}
            description={t("subtitle")}
            actions={
              <>
                {hasActiveFilters ? (
                  <Button variant="outline" size="sm" onClick={() => router.push("/legai/matters")} className="gap-1.5">
                    <X className="size-3.5" /> {t("buttons.clearFilters")}
                  </Button>
                ) : null}
                <Button variant="outline" size="sm" className="gap-1.5" onClick={() => { /* upload handled elsewhere */ }}>
                  <Upload className="size-3.5" /> {t("buttons.import")}
                </Button>
                <Button onClick={() => setCreateOpen(true)} size="sm" className="gap-1.5">
                  <Plus className="size-3.5" /> {t("matters.newMatter")}
                </Button>
              </>
            }
          />
        }
      >
        <div className="space-y-6 p-4 lg:p-6">
          {stats ? (
            <MattersOverview
              stats={stats}
              recent={matters.slice(0, 5)}
              deadlines={deadlines}
              tasks={tasks}
              onNewMatter={() => setCreateOpen(true)}
              onOpenMatter={openMatter}
              onOpenDeadline={(d) => router.push(`/legai/matters/${d.matterId}`)}
              onOpenTask={(t) => router.push(`/legai/matters/${t.matterId}`)}
              onViewAllMatters={() => router.push("/legai/matters?status=open")}
              onRunConflicts={() => router.push("/legai/matters/conflicts")}
              onOpenTemplates={() => router.push("/legai/documents/templates")}
            />
          ) : null}

          <div className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-medium">{t("scopes.all")}</h2>
            </div>
            <MatterSearch
              filters={filters}
              sort={sort}
              onFiltersChange={(next) => {
                setFilters((f) => ({ ...f, ...next }));
                updateUrl(next);
              }}
              onReset={() => {
                setFilters({});
                router.push("/legai/matters");
              }}
              onSortChange={setSort}
            />
            {error ? (
              <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/5 p-3 text-xs text-destructive">
                {error} <Button variant="link" size="sm" className="h-auto p-0 text-xs" onClick={reload}>{t("messages.retry")}</Button>
              </div>
            ) : null}
            <MatterLibrary
              matters={matters}
              loading={loading}
              view={view}
              onViewChange={setView}
              sort={sort}
              onSortChange={(key) => setSort((s) => ({ ...s, key }))}
              onOpen={openMatter}
              onFavoriteChange={(m, next) => {
                // optimistic; wire to API when available
                void next;
                void m;
              }}
              emptyAction={{ label: t("newMatter"), onClick: () => setCreateOpen(true) }}
            />
          </div>
        </div>
      </MattersShell>

      <CreateMatterDialog open={createOpen} onOpenChange={(v) => { setCreateOpen(v); if (!v) reload(); }} />
    </MattersProvider>
  );
}
