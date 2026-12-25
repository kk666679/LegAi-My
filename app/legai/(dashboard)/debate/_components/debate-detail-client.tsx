"use client";

import * as React from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Swords } from "lucide-react";
import { apiClient } from "@/clients";
import { PageHeader } from "@/components/shared/PageHeader";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DebateNavigation } from "./debate-navigation";
import {
  DebateStatusBadge,
  DebateLiveState,
  DebateProgressInline,
  DebateRounds,
  ArgumentList,
  DebateScoreboard,
  DebateTranscript,
} from "@/components/debate";
import type { DebateArgument, DebateEntry, DebateRound, DebateScoreRow, DebateStatus } from "@/types/debate";

function mapStatus(status: unknown): DebateStatus {
  const s = String(status ?? "").toLowerCase();
  if (s === "completed" || s === "done" || s === "succeeded") return "completed";
  if (s === "running" || s === "active" || s === "in_progress") return "running";
  if (s === "queued" || s === "pending" || s === "waiting") return "waiting";
  if (s === "failed" || s === "error") return "error";
  if (s === "cancelled" || s === "canceled") return "cancelled";
  if (s === "paused") return "paused";
  return "ready";
}

export function DebateDetailClient() {
  const params = useParams();
  const jobId = params.jobId as string;

  const { data, isLoading, isError, error, refetch } = apiClient.debate.getById.useQuery(jobId);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <DebateNavigation />
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="space-y-6">
        <DebateNavigation />
        <div className="text-center py-12">
          <Swords className="size-12 mx-auto text-destructive" />
          <h2 className="mt-4 text-xl font-semibold">Debate not found</h2>
          <p className="mt-2 text-muted-foreground">The debate job you're looking for doesn't exist or you don't have access.</p>
          <Button asChild className="mt-4"><Link href="/legai/debate">Back to debates</Link></Button>
        </div>
      </div>
    );
  }

  const raw: any = data;
  const status = mapStatus(raw.status);
  const roundsRaw = Array.isArray(raw.rounds) ? raw.rounds : [];

  const rounds: DebateRound[] = roundsRaw.map((r: any, idx: number) => ({
    id: String(r.id ?? `round-${idx + 1}`),
    index: Number(r.round ?? idx + 1),
    type: idx === 0 ? "opening" : idx === roundsRaw.length - 1 ? "closing" : "argument",
    title: `Round ${r.round ?? idx + 1}`,
    status: "completed",
    participantIds: r.agent ? [String(r.agent)] : [],
  }));

  const entries: DebateEntry[] = roundsRaw.map((r: any, idx: number) => ({
    id: String(r.id ?? `entry-${idx + 1}`),
    roundId: String(r.id ?? `round-${idx + 1}`),
    participantId: String(r.agent ?? "agent"),
    role: "ai" as const,
    side: String(r.agent ?? "").toLowerCase().includes("opponent") || String(r.agent ?? "").toLowerCase().includes("defend")
      ? "opponent"
      : "proponent",
    kind: "argument" as const,
    content: String(r.argument ?? r.content ?? ""),
    timestamp: raw.createdAt ?? new Date().toISOString(),
    confidence: typeof r.score === "number" ? (r.score > 1 ? r.score / 100 : r.score) : undefined,
    citations: Array.isArray(r.citations) ? r.citations.map((c: string, i: number) => ({ id: `${idx}-c-${i}`, label: String(c) })) : undefined,
    generatedByAi: true,
  }));

  const args: DebateArgument[] = roundsRaw.map((r: any, idx: number) => ({
    id: String(r.id ?? `arg-${idx + 1}`),
    kind: "argument" as const,
    side: String(r.agent ?? "").toLowerCase().includes("opponent") || String(r.agent ?? "").toLowerCase().includes("defend")
      ? "opponent"
      : "proponent",
    participantId: String(r.agent ?? "agent"),
    roundId: String(r.id ?? `round-${idx + 1}`),
    claim: String(r.argument ?? r.content ?? ""),
    citations: Array.isArray(r.citations) ? r.citations.map((c: string, i: number) => ({ id: `${idx}-c-${i}`, label: String(c) })) : undefined,
    confidence: typeof r.score === "number" ? (r.score > 1 ? r.score / 100 : r.score) : undefined,
    timestamp: raw.createdAt ?? new Date().toISOString(),
    generatedByAi: true,
  }));

  const scoreRows: DebateScoreRow[] = (() => {
    const byAgent = new Map<string, number[]>();
    for (const r of roundsRaw) {
      const agent = String(r.agent ?? "Agent");
      const score = typeof r.score === "number" ? (r.score > 1 ? r.score : r.score * 100) : null;
      if (score == null) continue;
      byAgent.set(agent, [...(byAgent.get(agent) ?? []), score]);
    }
    return Array.from(byAgent.entries()).map(([participantId, scores]) => {
      const overall = scores.reduce((a, b) => a + b, 0) / scores.length;
      return {
        participantId,
        overall: Math.round(overall),
        criteria: [{ criterion: "legal-reasoning" as const, label: "Legal reasoning", score: Math.round(overall) }],
      };
    });
  })();

  const completedRounds = rounds.filter((r) => r.status === "completed").length;

  return (
    <div className="space-y-6">
      <DebateNavigation />
      <PageHeader
        title="Debate Result"
        description={
          <div className="flex flex-wrap items-center gap-2">
            <DebateStatusBadge status={status} />
            <DebateLiveState status={status} />
            <DebateProgressInline completed={completedRounds} total={rounds.length || 0} />
            {raw.winner ? <Badge variant="outline">Winner: {String(raw.winner)}</Badge> : null}
          </div>
        }
        actions={
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => void refetch()}>Refresh</Button>
            <Button asChild variant="outline" size="sm">
              <Link href="/legai/debate">Back to debates</Link>
            </Button>
          </div>
        }
      />

      {rounds.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center text-sm text-muted-foreground">
            No rounds recorded for this debate yet.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Transcript</CardTitle>
              </CardHeader>
              <CardContent>
                <DebateTranscript entries={entries} rounds={rounds} />
              </CardContent>
            </Card>

            <div>
              <h2 className="mb-3 text-sm font-semibold">Arguments</h2>
              <ArgumentList arguments={args} />
            </div>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader><CardTitle className="text-sm">Rounds</CardTitle></CardHeader>
              <CardContent>
                <DebateRounds rounds={rounds} />
              </CardContent>
            </Card>
            {scoreRows.length > 0 ? <DebateScoreboard rows={scoreRows} /> : null}
          </div>
        </div>
      )}
    </div>
  );
}
