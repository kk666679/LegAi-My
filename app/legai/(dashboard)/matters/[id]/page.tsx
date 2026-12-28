"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { MatterLoading, MatterNotFound } from "@/components/matters";
import { PageHeader } from "@/components/shared";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function MatterDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;
  const router = useRouter();
  const { t } = useTranslation("matters");
  const { data, isLoading, error } = apiClient.matters.getById.useQuery(id ? { id } : undefined, { enabled: !!id });

  if (isLoading) return <MatterLoading />;
  if (error || !data) return <MatterNotFound />;

  const m: any = data;

  return (
    <div className="space-y-6">
      <PageHeader
        title={m.title ?? m.name ?? t("singular")}
        description={m.description ?? m.matterNumber ?? id}
      />
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-base">{t("tabs.overview")}</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div><span className="text-muted-foreground">{t("statusLabel")}:</span> {m.status ?? "—"}</div>
            <div><span className="text-muted-foreground">{t("priorityLabel")}:</span> {m.priority ?? "—"}</div>
            <div><span className="text-muted-foreground">{t("practiceArea")}:</span> {m.matterType ?? m.practiceArea ?? "—"}</div>
            <div><span className="text-muted-foreground">{t("client")}:</span> {m.client?.name ?? m.clientName ?? "—"}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">{t("quickActions")}</CardTitle></CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            <button className="rounded-md border px-3 py-1.5 text-sm" onClick={() => router.push(`/legai/matters/${id}/timeline` as any)}>{t("timeline")}</button>
            <button className="rounded-md border px-3 py-1.5 text-sm" onClick={() => router.push(`/legai/documents?matterId=${id}`)}>{t("documents")}</button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
