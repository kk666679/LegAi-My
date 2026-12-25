"use client";
// app/legai/research/_components/research-home.tsx
import * as React from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { BarChart3, BookOpen, FileText, Sparkles } from "lucide-react";
import { Card } from "@/components/ui/card";
import { ResearchSearchBar } from "./research-search-bar";
import { ResearchScopeSelector } from "./research-scope-selector";
import { SessionCard } from "./session-card";
import { useResearch } from "./use-research";
import { DashboardMetrics, RecentActivityFeed, SavedResearch } from "@/components/dashboard";
import { apiClient } from "@/clients";
import {
  toDashboardActivity,
  toDashboardMetrics,
  toDashboardSavedItems,
} from "./legai-dashboard-adapters";
import type { ResearchScope } from "./types";

const SAMPLE_QUERIES = [
  "Is a domestic inquiry required before dismissal for misconduct?",
  "What are a director's fiduciary duties under the Companies Act 2016?",
  "Limitation period for a claim in contract in Malaysia",
  "Data subject access rights under the PDPA 2010",
];

const RETRIEVAL_COURT_FILTERS = {
  "federal-court": "FEDERAL",
  "court-of-appeal": "APPEAL",
  "high-court": "HIGH",
  "sessions-court": "SESSIONS",
  "magistrate-court": "MAGISTRATE",
} as const;

function isRetrievalCourtLevel(value: string): value is keyof typeof RETRIEVAL_COURT_FILTERS {
  return Object.hasOwn(RETRIEVAL_COURT_FILTERS, value);
}

export function ResearchHomePage() {
  const router = useRouter();
  const [query, setQuery] = React.useState("");
  const [searchResult, setSearchResult] = React.useState<any | null>(null);
  const [searchError, setSearchError] = React.useState<string | null>(null);
  const [scope, setScope] = React.useState<ResearchScope>({
    jurisdictions: ["MY"],
    kinds: ["case", "statute", "regulation", "practice-direction", "constitutional"],
    includeSecondary: false,
  });

  const retrieval = apiClient.research.search.useMutation();
  const { sessions, stats } = useResearch({ scope: "recent" });
  const metrics = React.useMemo(() => toDashboardMetrics(stats), [stats]);
  const savedItems = React.useMemo(() => toDashboardSavedItems(sessions), [sessions]);
  const activityItems = React.useMemo(() => toDashboardActivity(sessions), [sessions]);

  const handleSubmit = async () => {
    const searchQuery = query.trim();
    if (!searchQuery || retrieval.isPending) return;

      setSearchResult(null);
      setSearchError(null);
    try {
      const result = await retrieval.mutateAsync({
        query: searchQuery,
        jurisdiction: "MY",
        limit: 10,
      });
      setSearchResult(result);
      toast.success("Research completed");
    } catch (e) {
      const message = e instanceof Error ? e.message : "Could not queue research retrieval";
      setSearchError(message);
      toast.error("Could not start research");
    }
  };

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-4xl px-4 py-12">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-4 grid size-12 place-items-center rounded-2xl bg-primary/10 text-primary">
            <Sparkles className="size-6" />
          </div>
          <h1 className="text-3xl font-semibold tracking-tight">Legal research, grounded in Malaysian authority</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Ask a legal question. LegAI searches statutes, cases, and practice directions — every proposition is cited.
          </p>
        </div>

        <ResearchSearchBar
          value={query}
          onChange={setQuery}
          onSubmit={handleSubmit}
          submitting={retrieval.isPending}
          hero
        />

        {searchError ? (
          <p className="mt-3 text-sm text-destructive" role="alert">
            {searchError}
          </p>
        ) : null}

        {searchResult ? (
          <div className="mt-3 rounded-lg border border-border/60 bg-muted/30 p-3 text-sm space-y-2" role="status">
            <p className="font-medium">
              {searchResult.verification_status === "verified" ? "Verified" : searchResult.verification_status === "refused_unverified" ? "Refused" : "Draft (unverified)"}
              {searchResult.requires_human_approval ? " · requires human approval" : ""}
            </p>
            {Array.isArray(searchResult.warnings) && searchResult.warnings.length > 0 ? (
              <ul className="list-disc pl-5 text-xs text-muted-foreground">
                {searchResult.warnings.map((w: string, i: number) => <li key={i}>{w}</li>)}
              </ul>
            ) : null}
            {Array.isArray(searchResult.citations) && searchResult.citations.length > 0 ? (
              <div className="space-y-1">
                <p className="text-xs font-medium">Citations</p>
                {searchResult.citations.map((c: any, i: number) => (
                  <div key={i} className="rounded border border-border/40 p-2 text-xs">
                    <span className="font-medium">{c.citation}</span>
                    <span className="ml-2 text-muted-foreground">[{c.status}]</span>
                    {c.provenance?.snapshot_hash ? (
                      <span className="ml-2 text-muted-foreground">snapshot {c.provenance.snapshot_hash.slice(0, 12)}</span>
                    ) : null}
                    {Array.isArray(c.reasons) && c.reasons.length > 0 ? (
                      <p className="mt-1 text-muted-foreground">{c.reasons.join("; ")}</p>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : null}
            {Array.isArray(searchResult.results) && searchResult.results.length > 0 ? (
              <p className="text-xs text-muted-foreground">{searchResult.results.length} result(s) returned.</p>
            ) : null}
          </div>
        ) : null}

        <p className="mt-3 text-xs text-muted-foreground">
          Recent sessions, saved research, memos, and collections shown here are demo data and are not persisted.
        </p>

        <div className="mt-3 flex items-start justify-between gap-4">
          <ResearchScopeSelector scope={scope} onChange={setScope} />
          <div className="hidden shrink-0 text-right text-[11px] text-muted-foreground md:block">
            {stats ? (
              <>
                <div>{stats.totalSessions} sessions</div>
                <div>{stats.totalAuthorities} authorities indexed</div>
              </>
            ) : null}
          </div>
        </div>

        <div className="mt-8">
          <p className="mb-3 text-xs font-medium uppercase tracking-wide text-muted-foreground">Try one of these</p>
          <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
            {SAMPLE_QUERIES.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setQuery(s)}
                className="flex items-start gap-2 rounded-lg border border-border/60 bg-card p-3 text-left text-sm transition-colors hover:border-primary/40 hover:bg-accent/30"
              >
                <BookOpen className="mt-0.5 size-3.5 shrink-0 text-muted-foreground" />
                {s}
              </button>
            ))}
          </div>
        </div>

        {sessions.length > 0 ? (
          <div className="mt-10">
            <div className="mb-3 flex items-center justify-between">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Recent research</p>
              <button
                type="button"
                onClick={() => router.push("/legai/research/history")}
                className="text-xs text-primary hover:underline"
              >
                View all
              </button>
            </div>
            <div className="space-y-2">
              {sessions.slice(0, 4).map((s) => (
                <SessionCard
                  key={s.id}
                  session={s}
                  variant="row"
                  onOpen={() => router.push(`/legai/research/${s.id}/results`)}
                />
              ))}
            </div>
          </div>
        ) : null}

        <div className="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Card className="flex items-start gap-3 p-4">
            <div className="rounded-md bg-blue-500/10 p-2 text-blue-600 dark:text-blue-400">
              <BookOpen className="size-4" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium">Grounding</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Malaysian legislation, case law, and MOHR practice notes.
              </p>
            </div>
          </Card>
          <Card className="flex items-start gap-3 p-4">
            <div className="rounded-md bg-emerald-500/10 p-2 text-emerald-600 dark:text-emerald-400">
              <FileText className="size-4" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium">Memos</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Auto-draft an IRAC memo from your findings. Edit before exporting.
              </p>
            </div>
          </Card>
          <Card className="flex items-start gap-3 p-4">
            <div className="rounded-md bg-violet-500/10 p-2 text-violet-600 dark:text-violet-400">
              <BarChart3 className="size-4" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium">Audit-ready</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Every step, source, and confidence is logged for review.
              </p>
            </div>
          </Card>
        </div>

        {metrics.length > 0 ? (
          <div className="mt-10">
            <DashboardMetrics metrics={metrics} />
          </div>
        ) : null}

        <div className="mt-10 grid grid-cols-1 gap-4 lg:grid-cols-2">
          <SavedResearch
            items={savedItems}
            heading="Saved research"
            compact
            onOpen={(item) => {
              if (item.href) router.push(item.href);
            }}
          />
          <RecentActivityFeed items={activityItems} heading="Recent activity" compact />
        </div>
      </div>
    </div>
  );
}
