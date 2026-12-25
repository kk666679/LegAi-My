"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { MatterLoading, MatterNotFound } from "@/components/matters";
import { PageHeader } from "@/components/shared";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function MatterDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;
  const router = useRouter();
  const { data, isLoading, error } = apiClient.matters.getById.useQuery(id ? { id } : undefined, { enabled: !!id });

  if (isLoading) return <MatterLoading />;
  if (error || !data) return <MatterNotFound />;

  const m: any = data;

  return (
    <div className="space-y-6">
      <PageHeader
        title={m.title ?? m.name ?? "Matter"}
        description={m.description ?? m.matterNumber ?? id}
        breadcrumbs={[
          { label: "Matters", href: "/legai/matters" },
          { label: m.title ?? "Matter" },
        ]}
      />
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-base">Details</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div><span className="text-muted-foreground">Status:</span> {m.status ?? "—"}</div>
            <div><span className="text-muted-foreground">Priority:</span> {m.priority ?? "—"}</div>
            <div><span className="text-muted-foreground">Practice area:</span> {m.matterType ?? m.practiceArea ?? "—"}</div>
            <div><span className="text-muted-foreground">Client:</span> {m.client?.name ?? m.clientName ?? "—"}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">Quick actions</CardTitle></CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            <button className="rounded-md border px-3 py-1.5 text-sm" onClick={() => router.push(`/legai/matters/${id}/timeline` as any)}>Timeline</button>
            <button className="rounded-md border px-3 py-1.5 text-sm" onClick={() => router.push(`/legai/documents?matterId=${id}`)}>Documents</button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
