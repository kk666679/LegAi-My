"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { apiClient } from "@/clients";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ScrollArea } from "@/components/ui/scroll-area";
import { AlertTriangle, Gavel } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { formatDate } from "@/lib/lawmate/utils";
import {
  MatterActivityFeed,
  MatterAIWorkspace,
  MatterAnalysis,
  MatterBilling,
  MatterConflicts,
  MatterDeadlines,
  MatterDocuments,
  MatterError,
  MatterLoading,
  MatterNotes,
  MatterNotFound,
  MatterParties,
  MatterTasks,
  MatterTeam,
  MatterTime,
  MatterWorkspace,
  MattersShell,
  type Matter,
  type MatterActivityEvent,
  type MatterAnalysisFinding,
  type MatterConflict,
  type MatterDeadline,
  type MatterInvoice,
  type MatterNote,
  type MatterParty,
  type MatterTask,
  type MatterTeamMember,
  type MatterTimeEntry,
} from "@/components/matters";

const PRIORITY_COLORS: Record<string, string> = {
  low: "bg-gray-100 text-gray-700",
  medium: "bg-blue-100 text-blue-700",
  normal: "bg-blue-100 text-blue-700",
  high: "bg-amber-100 text-amber-700",
  urgent: "bg-red-100 text-red-700",
};

function toMatter(m: any): Matter {
  return {
    id: m.id,
    matterNumber: m.matterNumber ?? m.id.slice(0, 8),
    name: m.title ?? m.name ?? "Untitled matter",
    description: m.description ?? undefined,
    status: (m.status ?? "open") as Matter["status"],
    priority: (m.priority ?? "normal") as Matter["priority"],
    practiceArea: m.matterType ?? m.practiceArea ?? "General",
    jurisdiction: m.jurisdiction ?? undefined,
    court: m.court ?? undefined,
    caseNumber: m.caseNumber ?? undefined,
    clientId: m.clientId ?? undefined,
    clientName: m.client?.name ?? undefined,
    leadId: m.assignedTo ?? undefined,
    openedAt: m.openedAt ?? m.createdAt ?? new Date().toISOString(),
    updatedAt: m.updatedAt ?? m.openedAt ?? new Date().toISOString(),
    closedAt: m.closedAt ?? undefined,
    nextDeadlineAt: m.deadlineAt ?? undefined,
    tags: [],
    conflictFlagged: false,
  };
}

export default function MatterDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;

  const matter = apiClient.matters.getById.useQuery({ id }, { staleTime: 30_000 });
  const timeline = apiClient.matters.getTimeline.useQuery({ matterId: id }, { staleTime: 30_000 });
  const alerts = apiClient.matters.getAlerts.useQuery({ matterId: id, limit: 20 }, { staleTime: 30_000 });
  const riskScores = apiClient.matters.getRiskScores.useQuery({ matterId: id }, { staleTime: 30_000 });
  const stats = apiClient.matters.getStats.useQuery({ matterId: id }, { staleTime: 60_000 });
  const documents = apiClient.documents.list.useQuery(
    { matterId: id, limit: 20 },
    { enabled: !!id, staleTime: 10_000, refetchInterval: (q: any) => {
      const docs = (q?.state?.data as any)?.documents ?? [];
      return docs.some((d: any) => ["uploaded", "queued", "processing"].includes(d.status)) ? 5000 : false;
    } }
  );
  const uploadDocument = apiClient.documents.create.useMutation();
  const deleteDocument = apiClient.documents.delete.useMutation();
  const [uploadError, setUploadError] = React.useState<string | null>(null);

  if (matter.isLoading) {
    return <MattersShell><MatterLoading variant="grid" rows={4} /></MattersShell>;
  }
  if (matter.isError) {
    return (
      <MattersShell>
        <MatterError
          description={matter.error instanceof Error ? matter.error.message : "Failed to load matter."}
          onRetry={() => { void matter.refetch(); }}
        />
      </MattersShell>
    );
  }
  if (!matter.data) {
    return (
      <MattersShell>
        <MatterNotFound onBack={() => router.push("/legai/matters")} />
      </MattersShell>
    );
  }

  const m = toMatter(matter.data as any);

  const timelineEvents: MatterActivityEvent[] = ((timeline.data as any[]) ?? []).map((e: any) => ({
    id: e.id,
    matterId: id,
    kind: "updated",
    actorName: e.actorName ?? undefined,
    timestamp: e.eventDate ?? e.createdAt ?? new Date().toISOString(),
    message: e.title ?? e.description ?? "Activity",
  }));

  const mappedDocs = ((documents.data as any)?.documents ?? []).map((d: any) => ({
    id: d.id,
    name: d.title ?? d.filename ?? "Document",
    type: d.docType ?? d.doc_type ?? "document",
    updatedAt: d.updatedAt ?? d.created_at ?? new Date().toISOString(),
  }));

  const conflicts: MatterConflict[] = Array.isArray((alerts.data as any)?.items ?? alerts.data)
    ? (((alerts.data as any)?.items ?? alerts.data) as any[])
        .filter((a: any) => String(a.kind ?? a.type ?? "").toLowerCase().includes("conflict"))
        .map((a: any) => ({ id: a.id, query: a.title ?? "Conflict", severity: (a.severity ?? "medium") as MatterConflict["severity"], matches: [], resolved: a.status === "resolved" }))
    : [];

  const analysisFindings: MatterAnalysisFinding[] = (((riskScores.data as any)?.items ?? riskScores.data) as any[] | undefined)?.map((r: any) => ({
    id: r.id,
    kind: "risk",
    title: r.riskType ?? r.category ?? r.label ?? "Risk",
    summary: r.reasoning ?? r.reason ?? undefined,
    severity: (String(r.level ?? "medium").toLowerCase()) as MatterAnalysisFinding["severity"],
    confidence: typeof r.score === "number" ? (r.score <= 1 ? r.score : r.score / 100) : undefined,
  })) ?? [];

  const emptyTasks: MatterTask[] = [];
  const emptyDeadlines: MatterDeadline[] = m.nextDeadlineAt
    ? [{ id: "next-deadline", matterId: id, title: "Next deadline", kind: "deadline", dueAt: m.nextDeadlineAt }]
    : [];
  const emptyTime: MatterTimeEntry[] = [];
  const emptyInvoices: MatterInvoice[] = [];
  const emptyNotes: MatterNote[] = [];
  const emptyParties: MatterParty[] = m.clientName
    ? [{ id: m.clientId ?? "client", name: m.clientName, role: "client", isPrimary: true }]
    : [];
  const emptyTeam: MatterTeamMember[] = m.leadId
    ? [{ id: m.leadId, userId: m.leadId, name: m.leadName ?? "Assigned", role: "associate", isLead: true }]
    : [];

  return (
    <MattersShell>
      <MatterWorkspace
        matter={m}
        defaultTab="overview"
        onFavoriteChange={() => { /* wire to API */ }}
        headerActions={
          <Button variant="outline" size="sm" onClick={async () => {
            try {
              await apiClient.matters.update.mutateAsync({ id, status: "closed" as any });
              void matter.refetch();
              void timeline.refetch();
            } catch (err) {
              console.error(err);
            }
          }}>
            Close matter
          </Button>
        }
        contextPanel={
          <div className="space-y-4">
            <Card>
              <CardHeader className="pb-2"><CardTitle className="text-sm">Details</CardTitle></CardHeader>
              <CardContent className="space-y-2 text-sm">
                <div><span className="text-muted-foreground">Status: </span><Badge variant="outline">{m.status}</Badge></div>
                <div><span className="text-muted-foreground">Priority: </span><Badge variant="secondary" className={cn(PRIORITY_COLORS[m.priority])}>{m.priority}</Badge></div>
                <div><span className="text-muted-foreground">Type: </span>{m.practiceArea}</div>
                <div><span className="text-muted-foreground">Jurisdiction: </span>{m.jurisdiction ?? "—"}</div>
                <div><span className="text-muted-foreground">Court: </span>{m.court ?? "—"}</div>
                <div><span className="text-muted-foreground">Case no.: </span>{m.caseNumber ?? "—"}</div>
                <div><span className="text-muted-foreground">Deadline: </span>{formatDate(m.nextDeadlineAt)}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2"><CardTitle className="flex items-center gap-2 text-sm"><AlertTriangle className="size-4 text-destructive" /> Alerts</CardTitle></CardHeader>
              <CardContent>
                {alerts.isLoading ? <Skeleton className="h-16 w-full" /> : ((alerts.data as any[]) ?? []).length > 0 ? (
                  <div className="space-y-2">
                    {((alerts.data as any[]) ?? []).slice(0, 5).map((a: any) => (
                      <div key={a.id} className="rounded-md border p-2">
                        <p className="text-xs font-medium">{a.title}</p>
                        <Badge variant="outline" className="mt-1 text-[10px]">{a.severity ?? "info"}</Badge>
                      </div>
                    ))}
                  </div>
                ) : <p className="text-xs text-muted-foreground">No open alerts</p>}
              </CardContent>
            </Card>
          </div>
        }
        tabs={[
          {
            id: "overview",
            label: "Overview",
            content: (
              <div className="space-y-4">
                {m.description ? <Card><CardHeader><CardTitle className="flex items-center gap-2 text-sm"><Gavel className="size-4" /> Description</CardTitle></CardHeader><CardContent><p className="text-sm">{m.description}</p></CardContent></Card> : null}
                <MatterAnalysis summary={m.description} findings={analysisFindings} />
              </div>
            ),
          },
          { id: "tasks", label: "Tasks", content: <MatterTasks tasks={emptyTasks} /> },
          { id: "deadlines", label: "Deadlines", content: <MatterDeadlines deadlines={emptyDeadlines} /> },
          { id: "time", label: "Time", content: <MatterTime matterId={id} entries={emptyTime} /> },
          { id: "billing", label: "Billing", content: <MatterBilling invoices={emptyInvoices} outstanding={0} /> },
          {
            id: "documents",
            label: "Documents",
            content: (
              <div className="space-y-3">
                {uploadError ? <p className="text-sm text-destructive" role="alert">{uploadError}</p> : null}
                <div className="flex items-center gap-2">
                  <label className="inline-flex cursor-pointer items-center">
                    <input type="file" className="hidden" accept=".pdf,.docx,.doc,.txt,.md,.html,.htm,.rtf" onChange={async (e) => {
                      const file = e.target.files?.[0];
                      e.target.value = "";
                      if (!file) return;
                      setUploadError(null);
                      try {
                        await uploadDocument.mutateAsync({ matterId: id, file });
                        void documents.refetch();
                        void timeline.refetch();
                      } catch (err) {
                        setUploadError(err instanceof Error ? err.message : "Upload failed");
                      }
                    }} />
                    <span className={cn("inline-flex items-center gap-2 rounded-md border px-3 py-2 text-sm font-medium", uploadDocument.isPending ? "opacity-60" : "hover:bg-accent")}>
                      {uploadDocument.isPending ? "Uploading..." : "Upload document"}
                    </span>
                  </label>
                </div>
                <MatterDocuments matterId={id} documents={mappedDocs} onOpen={(docId) => router.push(`/legai/documents/${docId}/preview`)} />
              </div>
            ),
          },
          { id: "parties", label: "Parties", content: <MatterParties parties={emptyParties} /> },
          { id: "team", label: "Team", content: <MatterTeam members={emptyTeam} /> },
          { id: "notes", label: "Notes", content: <MatterNotes notes={emptyNotes} /> },
          { id: "conflicts", label: "Conflicts", content: <MatterConflicts conflicts={conflicts} /> },
          { id: "permissions", label: "Permissions", content: <p className="text-sm text-muted-foreground">Permissions are managed at workspace level.</p> },
          {
            id: "ai",
            label: "AI",
            content: (
              <MatterAIWorkspace
                assistantSlot={<p className="text-sm text-muted-foreground">Open the Assistant to analyze this matter with full context.</p>}
                insightsSlot={<MatterAnalysis summary={m.description} findings={analysisFindings} />}
                documentsSlot={<MatterDocuments matterId={id} documents={mappedDocs} onOpen={(docId) => router.push(`/legai/documents/${docId}/preview`)} />}
              />
            ),
          },
          { id: "activity", label: "Activity", content: <MatterActivityFeed events={timelineEvents} /> },
          {
            id: "analytics",
            label: "Analytics",
            content: stats.isLoading ? <Skeleton className="h-40 w-full" /> : stats.data ? (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <Card><CardContent className="p-4"><p className="text-xs text-muted-foreground">Total</p><p className="text-2xl font-bold tabular-nums">{(stats.data as any).total ?? 0}</p></CardContent></Card>
                <Card><CardContent className="p-4"><p className="text-xs text-muted-foreground">Open</p><p className="text-2xl font-bold tabular-nums">{(stats.data as any).byStatus?.open ?? 0}</p></CardContent></Card>
                <Card><CardContent className="p-4"><p className="text-xs text-muted-foreground">Active</p><p className="text-2xl font-bold tabular-nums">{(stats.data as any).byStatus?.active ?? 0}</p></CardContent></Card>
                <Card><CardContent className="p-4"><p className="text-xs text-muted-foreground">Closed</p><p className="text-2xl font-bold tabular-nums">{(stats.data as any).byStatus?.closed ?? 0}</p></CardContent></Card>
              </div>
            ) : <p className="text-sm text-muted-foreground">No statistics available.</p>,
          },
        ]}
      />
    </MattersShell>
  );
}
