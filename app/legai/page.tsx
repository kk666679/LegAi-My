"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Bot,
  Upload,
  Sparkles,
  Briefcase,
  ArrowRight,
  ArrowUpRight,
  AlertTriangle,
  FileText,
  BookOpen,
  Activity,
  Plus,
  Gavel,
  CheckCircle2,
  CircleDashed,
  Server,
  Scale,
  CalendarClock,
  FileSignature,
  Send,
  ShieldCheck,
  BarChart3,
  Bell,
  History,
  FileCheck,
  Loader2,
  RefreshCw,
  Workflow,
  type LucideIcon,
} from "lucide-react";
import { DashboardShell } from "@/components/dashboard";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import { LegalDisclaimer } from "@/components/lawmate/LegalDisclaimer";
import { CreateMatterDialog } from "@/components/lawmate/CreateMatterDialog";
import { UploadDialog } from "@/components/lawmate/UploadDialog";
import { QuickPromptSheet } from "@/components/lawmate/QuickPromptSheet";
import {
  DashboardStateBoundary,
  RecentActivityFeed,
  CreditUsageDashboard,
  type ActivityItem,
} from "@/components/dashboard";
import type { UsageSummary } from "@/components/dashboard/types";
import { apiClient } from "@/clients";
import { useAuth } from "@/components/auth-provider";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { PermissionGate } from "@/components/shared/PermissionGate";
import { DashboardSkeleton, ListSkeleton } from "@/components/shared/PageSkeleton";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { greeting, relativeTime } from "@/lib/lawmate/utils";
import { CREDIT_VALUE_PER_UNIT } from "@/lib/pricing-client";
import { cn } from "@/lib/utils";
import { DOC_TYPES } from "@/hooks/useDocuments";

// ─────────────────────────────────────────────────────────────
// Types — apiClient is intentionally typed as `any` upstream,
// so narrow the shapes we actually consume here.
// ─────────────────────────────────────────────────────────────

interface MatterSummary {
  id: string;
  title: string;
  matterNumber: string;
  status: string;
  priority: string;
  matterType?: string;
  updatedAt?: string;
  client?: { id: string; name: string } | null;
  _count?: { agentActions: number; alerts: number };
}

interface DocumentSummary {
  id: string;
  title: string;
  docType: string;
  status: string;
  version: number;
  updatedAt?: string;
  tags?: string[];
}

interface PendingAction {
  id: string;
  agentName: string;
  actionType: string;
  authLevel: number;
  title: string;
  createdAt?: string;
  matter?: { title: string; matterNumber: string } | null;
}

interface AuditLogEntry {
  id: string;
  agentName: string;
  action: string;
  durationMs?: number | null;
  confidence?: number | null;
  createdAt?: string;
}

interface AttentionRequired {
  deadlineSoon: Array<{
    id: string;
    title: string;
    matterNumber: string;
    deadlineAt?: string | null;
    client?: { name: string } | null;
  }>;
  staleMatters: Array<{ id: string; title: string; matterNumber: string }>;
  criticalAlerts: Array<{
    id: string;
    title: string;
    severity: string;
    matter?: { title: string } | null;
  }>;
}

interface QueueHealth {
  status: "healthy" | "degraded";
  queues: Record<string, { waiting?: number; active?: number; failed?: number }>;
  timestamp?: string;
}

interface MattersStats {
  total: number;
  byStatus: Record<string, number>;
  byPriority: Record<string, number>;
}

interface DocumentsStats {
  total: number;
  byStatus: Record<string, number>;
  recentActivity: number;
}

interface AlertSummary {
  id: string;
  title: string;
  severity: string;
  createdAt?: string;
  matter?: { title: string; matterNumber: string } | null;
}

interface AgentActivityRow {
  name: string;
  lastAction: string;
  at?: string;
  count: number;
}

// ─────────────────────────────────────────────────────────────
// Constants & helpers
// ─────────────────────────────────────────────────────────────

const DOC_TYPE_LABEL: Record<string, string> = Object.fromEntries(
  DOC_TYPES.map((t) => [t.value, t.label]),
);

const MODULES: { label: string; href: string; icon: LucideIcon }[] = [
  { label: "Legal Research", href: "/legai/research", icon: BookOpen },
  { label: "Documents", href: "/legai/documents", icon: FileText },
  { label: "Document Analysis", href: "/legai/analysis", icon: BarChart3 },
  { label: "Contracts", href: "/legai/contracts", icon: FileCheck },
  { label: "Automations", href: "/legai/automations", icon: Workflow },
  { label: "Risk Engine", href: "/legai/risk", icon: ShieldCheck },
  { label: "Debate Simulation", href: "/legai/debate", icon: Scale },
  { label: "Change Monitor", href: "/legai/monitor", icon: Bell },
  { label: "Analytics", href: "/legai/analytics", icon: BarChart3 },
  { label: "Audit Trail", href: "/legai/audit", icon: Gavel },
  { label: "Activity History", href: "/legai/history", icon: History },
  { label: "Saved Items", href: "/legai/saved", icon: FileText },
];

const MODULE_I18N: Record<string, string> = {
  "Legal Research": "modules.legalResearch",
  Documents: "modules.documents",
  "Document Analysis": "modules.documentAnalysis",
  Contracts: "modules.contracts",
  Automations: "modules.automations",
  "Risk Engine": "modules.riskEngine",
  "Debate Simulation": "modules.debateSimulation",
  "Change Monitor": "modules.changeMonitor",
  Analytics: "modules.analytics",
  "Audit Trail": "modules.auditTrail",
  "Activity History": "modules.activityHistory",
  "Saved Items": "modules.savedItems",
};

const QUICK_ACTIONS = [
  { href: "/legai/research", icon: BookOpen, label: "Run legal research", desc: "Malaysian statutes & cases" },
  { href: "/legai/documents/studio", icon: FileSignature, label: "Draft a document", desc: "AI drafting studio" },
  { href: "/legai/contracts", icon: FileCheck, label: "Review a contract", desc: "Clause & risk analysis" },
  { href: "/legai/monitor", icon: Bell, label: "Check regulatory updates", desc: "Monitoring & impact" },
] as const;

const QUICK_ACTION_I18N: Record<string, { label: string; desc: string }> = {
  "Run legal research": { label: "quickActions.legalResearch", desc: "quickActions.legalResearchDesc" },
  "Draft a document": { label: "quickActions.draftDocument", desc: "quickActions.draftDocumentDesc" },
  "Review a contract": { label: "quickActions.reviewContract", desc: "quickActions.reviewContractDesc" },
  "Check regulatory updates": { label: "quickActions.regulatoryUpdates", desc: "quickActions.regulatoryUpdatesDesc" },
};

const KNOWN_AGENTS = [
  "Research Agent",
  "Drafting Agent",
  "Regulatory Agent",
  "Compliance Agent",
  "Document Intelligence Agent",
];

function formatDate(iso?: string | null) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleDateString("en-MY", { day: "numeric", month: "short" });
  } catch {
    return "—";
  }
}

/** Whole days until a deadline; negative when already past. */
function daysUntil(iso?: string | null) {
  if (!iso) return null;
  const ms = new Date(iso).getTime() - Date.now();
  if (Number.isNaN(ms)) return null;
  return Math.ceil(ms / 86_400_000);
}

function deadlineTone(days: number | null) {
  if (days === null) return { text: "text-muted-foreground", label: "No date", width: "0%" };
  if (days < 0) return { text: "text-destructive", label: `${Math.abs(days)}d overdue`, width: "100%" };
  if (days === 0) return { text: "text-destructive", label: "Due today", width: "100%" };
  if (days <= 3) return { text: "text-amber-500", label: `${days}d left`, width: "85%" };
  return { text: "text-foreground", label: `${days}d left`, width: "55%" };
}

function humaniseKey(value: string) {
  return value.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
}

function toActivityItems(logs: readonly AuditLogEntry[]): ActivityItem[] {
  return logs.map((entry) => ({
    id: entry.id,
    kind: "artifact_generated" as const,
    title: entry.action.replace(/_/g, " "),
    detail: [
      entry.agentName,
      entry.durationMs != null ? `${entry.durationMs}ms` : null,
      entry.confidence != null ? `${Math.round(entry.confidence * 100)}% confidence` : null,
    ]
      .filter(Boolean)
      .join(" · "),
    at: entry.createdAt ?? new Date().toISOString(),
  }));
}

interface CreditUsageData {
  currentBalance: number;
  totalAllocated: number;
  totalConsumed: number;
  planCredits: number;
  usagePercentage: number;
  remainingCredits: number;
  recentTransactions: Array<{
    id: string;
    type: string;
    amount: number;
    balanceAfter: number;
    description: string | null;
    createdAt: Date;
  }> | [];
}

function toUsageSummary(data: CreditUsageData | null | undefined): UsageSummary | null {
  if (!data) return null;
  const used = data.totalConsumed;
  const total = data.totalAllocated || data.planCredits;
  const remaining = data.remainingCredits;
  const percent = data.usagePercentage ?? 0;
  const daily = data.recentTransactions.slice(0, 7)
    .map((tx) => ({
      label: new Date(tx.createdAt).toLocaleDateString("en-MY", { weekday: "short" }),
      value: Math.abs(tx.amount),
    })) ?? [];
  return {
    totalAllocated: total,
    used,
    remaining,
    percentConsumed: percent,
    daily,
    period: "day",
    valuePerCredit: CREDIT_VALUE_PER_UNIT,
    currency: "MYR",
  };
}

function extractList<T extends Record<string, unknown>>(data: T | undefined, key: keyof T): unknown[] {
  const value = data?.[key];
  return Array.isArray(value) ? value : [];
}

// ─────────────────────────────────────────────────────────────
// Dashboard data hook — keeps the page component declarative.
// ─────────────────────────────────────────────────────────────

function useDashboardData() {
  const mattersStats = apiClient.matters.stats.useQuery(undefined, { staleTime: 30_000 });
  const mattersList = apiClient.matters.list.useQuery({ limit: 5 }, { staleTime: 30_000 });
  const docsStats = apiClient.documents.stats.useQuery(undefined, { staleTime: 30_000 });
  const docsList = apiClient.documents.list.useQuery({ limit: 5 }, { staleTime: 30_000 });
  const attention = apiClient.matters.getAttentionRequired.useQuery(undefined, { staleTime: 30_000 });
  const alerts = apiClient.matters.getAlerts.useQuery({ limit: 10 }, { staleTime: 30_000 });
  const pendingActions = apiClient.hitl.listPending.useQuery({ limit: 5 }, { staleTime: 30_000 });
  const queueHealth = apiClient.agents.queueHealth.useQuery(undefined, {
    staleTime: 60_000,
    refetchInterval: 120_000,
  });
  const creditUsage = apiClient.subscription.getCreditUsage.useQuery(undefined, {
    staleTime: 60_000,
    refetchInterval: 120_000,
  });
  const logs = apiClient.agents.getAuditLogs.useQuery({ limit: 8 }, { staleTime: 30_000 });

  const queries = [
    mattersStats,
    mattersList,
    docsStats,
    docsList,
    attention,
    alerts,
    pendingActions,
    queueHealth,
    creditUsage,
    logs,
  ];

  const loading =
    mattersStats.isLoading ||
    mattersList.isLoading ||
    docsStats.isLoading ||
    docsList.isLoading ||
    attention.isLoading ||
    alerts.isLoading ||
    pendingActions.isLoading ||
    queueHealth.isLoading ||
    creditUsage.isLoading ||
    logs.isLoading;

  const failed = [
    mattersStats.error && "matters",
    mattersList.error && "the matters list",
    docsStats.error && "document statistics",
    docsList.error && "the document list",
    attention.error && "attention items",
    alerts.error && "alerts",
    pendingActions.error && "pending actions",
    queueHealth.error && "queue health",
    creditUsage.error && "credit usage",
    logs.error && "audit logs",
  ].filter(Boolean) as string[];

  const isRefreshing =
    mattersStats.isRefetching ||
    docsStats.isRefetching ||
    mattersList.isRefetching ||
    docsList.isRefetching;

  const refreshAll = () => {
    for (const q of queries) void q.refetch();
  };

  return {
    mattersStats,
    mattersList,
    docsStats,
    docsList,
    attention,
    alerts,
    pendingActions,
    queueHealth,
    creditUsage,
    logs,
    loading,
    failed,
    isRefreshing,
    refreshAll,
  };
}

// ─────────────────────────────────────────────────────────────
// Page
// ─────────────────────────────────────────────────────────────

export default function DashboardHomePage() {
  const router = useRouter();
  const { t } = useTranslation("dashboard");
  const { user } = useAuth();
  const [askOpen, setAskOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [matterOpen, setMatterOpen] = useState(false);
  const [now, setNow] = useState<Date | null>(null);
  const [ask, setAsk] = useState("");
  const askRef = useRef<HTMLInputElement>(null);

  useEffect(() => setNow(new Date()), []);

  const me = apiClient.auth.me.useQuery(undefined, { staleTime: 60_000 });
  const data = useDashboardData();
  const {
    mattersStats,
    mattersList,
    docsStats,
    docsList,
    attention,
    alerts,
    pendingActions,
    queueHealth,
    creditUsage,
    logs,
    loading,
    failed,
    isRefreshing,
    refreshAll,
  } = data;

  const displayName = user?.name ?? me.data?.name ?? user?.email?.split("@")[0] ?? "there";
  const orgName = user?.org?.name ?? me.data?.org?.name;

  const mStats = (mattersStats.data ?? null) as MattersStats | null;
  const dStats = (docsStats.data ?? null) as DocumentsStats | null;
  const recentMatters = extractList(mattersList.data as Record<string, unknown>, "matters") as MatterSummary[];
  const recentDocs = extractList(docsList.data as Record<string, unknown>, "documents") as DocumentSummary[];
  const attentionData = (attention.data ?? null) as AttentionRequired | null;
  const pending = ((pendingActions.data ?? []) as PendingAction[]).slice(0, 5);
  const openAlerts = ((alerts.data ?? []) as AlertSummary[]).slice(0, 4);
  const health = (queueHealth.data ?? null) as QueueHealth | null;
  const usageSummary = toUsageSummary(creditUsage.data ?? null);
  const auditItems = useMemo(
    () => toActivityItems((logs.data ?? []) as AuditLogEntry[]),
    [logs.data],
  );
  const auditStatus = logs.isLoading ? "loading" : logs.isError ? "error" : "success";
  const logsError = logs.error ?? null;

  const activeMatters = (mStats?.byStatus.active ?? 0) + (mStats?.byStatus.open ?? 0);
  const urgentMatters = mStats?.byPriority.urgent ?? mStats?.byPriority.high ?? 0;
  const docsInReview = dStats?.byStatus.review ?? 0;
  const docsDraft = dStats?.byStatus.draft ?? 0;

  const dateLabel = now
    ? now.toLocaleDateString("en-MY", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric",
      })
    : " ";

  const timeline = useMemo(() => {
    if (!attentionData) return [];
    const deadlines = attentionData.deadlineSoon
      .map((m) => ({
        id: m.id,
        title: m.title,
        subtitle: m.client?.name ?? m.matterNumber,
        when: m.deadlineAt ?? null,
      }))
      .sort((a, b) => (a.when ?? "").localeCompare(b.when ?? ""));
    const stale = attentionData.staleMatters.slice(0, 3).map((m) => ({
      id: m.id,
      title: m.title,
      subtitle: m.matterNumber,
      when: null as string | null,
    }));
    return [...deadlines, ...stale];
  }, [attentionData]);

  const complianceScore = useMemo(() => {
    if (!attentionData && !alerts.data) return null;
    const critical =
      (attentionData?.criticalAlerts?.length ?? 0) +
      openAlerts.filter((a) => a.severity === "critical").length;
    const overdue = (attentionData?.deadlineSoon ?? []).filter(
      (m) => (daysUntil(m.deadlineAt) ?? 1) < 0,
    ).length;
    const stale = attentionData?.staleMatters?.length ?? 0;
    const penalty = Math.min(60, critical * 12 + overdue * 8 + stale * 3);
    return Math.max(0, 100 - penalty);
  }, [attentionData, alerts.data, openAlerts]);

  const agentActivity = useMemo<AgentActivityRow[]>(() => {
    const byAgent = new Map<string, AgentActivityRow>();
    for (const entry of (logs.data ?? []) as AuditLogEntry[]) {
      const key = entry.agentName || "Agent";
      const cur =
        byAgent.get(key) ?? { name: key, lastAction: entry.action, at: entry.createdAt, count: 0 };
      cur.count += 1;
      if (!cur.at || (entry.createdAt && entry.createdAt > cur.at)) {
        cur.at = entry.createdAt;
        cur.lastAction = entry.action;
      }
      byAgent.set(key, cur);
    }
    for (const k of KNOWN_AGENTS) {
      if (!byAgent.has(k)) byAgent.set(k, { name: k, lastAction: "No recent run", count: 0 });
    }
    return Array.from(byAgent.values()).slice(0, 6);
  }, [logs.data]);

  const hasQueueData = !!health?.queues && Object.keys(health.queues).length > 0;

  const submitAsk = (value: string) => {
    const text = value.trim();
    if (!text) return;
    router.push(`/legai/assistant?q=${encodeURIComponent(text)}`);
  };

  return (
    <DashboardShell>
      {loading && !mattersStats.data ? (
        <DashboardSkeleton />
      ) : (
        <div className="space-y-6 sm:space-y-8">
          <PageHeader
            title={`${greeting()}, ${displayName.split(" ")[0]}`}
            description={
              <>
                {dateLabel}
                {orgName ? (
                  <>
                    {" · "}
                    <span className="inline-flex items-center gap-1">
                      <Scale className="size-3" aria-hidden />
                      {orgName}
                    </span>
                  </>
                ) : null}
                {" · "}<span>{t("overview")}</span>
              </>
            }
            actions={
              <>
                <Button
                  onClick={refreshAll}
                  variant="outline"
                  size="sm"
                  className="gap-2"
                  disabled={isRefreshing}
                  aria-label={t("aria.refresh")}
                >
                  {isRefreshing ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    <RefreshCw className="size-4" />
                  )}
                  {t("actions.refresh")}
                </Button>
                <Button onClick={() => setUploadOpen(true)} variant="outline" size="sm" className="gap-2">
                  <Upload className="size-4" /> {t("actions.upload")}
                </Button>
                <Button onClick={() => setMatterOpen(true)} variant="outline" size="sm" className="gap-2">
                  <Plus className="size-4" /> {t("actions.newMatter")}
                </Button>
                <Button onClick={() => setAskOpen(true)} size="sm" className="gap-2">
                  <Bot className="size-4" /> {t("actions.askLawMate")}
                </Button>
              </>
            }
          />

          <LegalDisclaimer compact />

          {failed.length > 0 && (
              <Alert variant="destructive" className="border-destructive/30">
                <AlertTriangle className="size-4" />
                <div className="min-w-0 flex-1">
                  <AlertTitle>{t("alert.loadErrorTitle")}</AlertTitle>
                  <AlertDescription className="flex flex-wrap items-center gap-3">
                    <span>
                      {t("alert.loadErrorBody", {
                        failed: failed.join(", "),
                      })}
                    </span>
                    <Button size="sm" variant="outline" onClick={refreshAll}>
                      {t("actions.retry")}
                    </Button>
                  </AlertDescription>
                </div>
              </Alert>
          )}

          <AskBar
            ask={ask}
            setAsk={setAsk}
            askRef={askRef}
            onSubmit={submitAsk}
            t={t}
          />

          <KpiGrid
            activeMatters={activeMatters}
            urgentMatters={urgentMatters}
            totalMatters={mStats?.total ?? 0}
            pendingCount={pendingActions.data?.length ?? 0}
            pendingLoading={pendingActions.isLoading}
            docsTotal={dStats?.total ?? 0}
            docsDraft={docsDraft}
            docsInReview={docsInReview}
            docsLoading={docsStats.isLoading}
            deadlineCount={attentionData?.deadlineSoon.length ?? 0}
            attentionLoading={attention.isLoading}
            alertCount={alerts.data?.length ?? 0}
            alertsLoading={alerts.isLoading}
            complianceScore={complianceScore}
            activeAgents={
              hasQueueData
                ? Object.values(health?.queues ?? {}).reduce((n, q) => n + (q.active ?? 0), 0)
                : agentActivity.filter((a) => a.count > 0).length
            }
            agentSub={
              hasQueueData
                ? health?.status === "healthy"
                  ? t("kpi.queuesHealthy")
                  : t("kpi.queueAttention")
                : t("kpi.basedOnActivity")
            }
            agentsLoading={queueHealth.isLoading || logs.isLoading}
            mattersLoading={mattersStats.isLoading}
          />

          <div className="grid gap-4 xl:grid-cols-3">
            <MattersOverviewCard
              matters={recentMatters}
              loading={mattersList.isLoading}
            />
            <DeadlineCalendarCard timeline={timeline} loading={attention.isLoading} />
          </div>

          <div className="grid gap-4 xl:grid-cols-3">
            <AgentActivityCard agents={agentActivity} loading={logs.isLoading} hasAudit={auditItems.length > 0} />
            <RegulatoryAlertsCard alerts={openAlerts} loading={alerts.isLoading} />
          </div>

          <div className="grid gap-4 xl:grid-cols-3">
            <PermissionGate permission="view_audit_log">
              <RecentActivityCard
                status={auditStatus}
                items={auditItems}
                error={logsError}
                onRetry={() => void logs.refetch()}
              />
            </PermissionGate>
            <PendingApprovalsCard pending={pending} loading={pendingActions.isLoading} />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <SystemStatusCard health={health} loading={queueHealth.isLoading} hasQueueData={hasQueueData} />
            <CreditUsageCard
              summary={usageSummary}
              status={creditUsage.isLoading ? "loading" : creditUsage.isError ? "error" : "success"}
              error={creditUsage.error ?? null}
              onRetry={() => void creditUsage.refetch()}
              upgradeHref="/pricing"
            />
            <RecentDocumentsCard docs={recentDocs} loading={docsList.isLoading} />
            <QuickActionsCard t={t} />
          </div>

          <p className="pb-2 text-center text-[11px] text-muted-foreground">
            {t("disclaimer")}
          </p>
        </div>
      )}

      <QuickPromptSheet open={askOpen} onOpenChange={setAskOpen} />
      <UploadDialog open={uploadOpen} onOpenChange={setUploadOpen} />
      <CreateMatterDialog open={matterOpen} onOpenChange={setMatterOpen} />
    </DashboardShell>
  );
}

// ─────────────────────────────────────────────────────────────
// Section components
// ─────────────────────────────────────────────────────────────

function AskBar({
  ask,
  setAsk,
  askRef,
  onSubmit,
  t,
}: {
  ask: string;
  setAsk: (v: string) => void;
  askRef: React.RefObject<HTMLInputElement | null>;
  onSubmit: (v: string) => void;
  t: (k: string, vars?: Record<string, unknown>, d?: string) => string;
}) {
  return (
    <Card className="border-primary/10 bg-gradient-to-r from-primary/[0.03] to-transparent">
      <CardContent className="p-4 sm:p-5">
        <form
          className="flex flex-col gap-2 sm:flex-row"
          onSubmit={(e) => {
            e.preventDefault();
            onSubmit(ask);
          }}
        >
          <div className="relative min-w-0 flex-1">
            <Bot
              className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden
            />
            <input
              ref={askRef}
              value={ask}
              onChange={(e) => setAsk(e.target.value)}
              placeholder={t("askBar.placeholder")}
              aria-label={t("askBar.ariaLabel")}
              className="h-11 w-full rounded-lg border bg-background pl-9 pr-3 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
            />
          </div>
          <Button type="submit" className="h-11 gap-2" disabled={!ask.trim()}>
            <Send className="size-4" /> {t("askBar.button")}
          </Button>
        </form>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {MODULES.map((m) => {
            const Icon = m.icon;
            return (
              <Link
                key={m.href}
                href={m.href}
                className="inline-flex items-center gap-1.5 rounded-full border bg-background/70 px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:border-primary/30 hover:text-foreground"
              >
                <Icon className="size-3" aria-hidden />
                {t(MODULE_I18N[m.label], undefined, m.label)}
              </Link>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

function KpiGrid(props: {
  activeMatters: number;
  urgentMatters: number;
  totalMatters: number;
  pendingCount: number;
  pendingLoading: boolean;
  docsTotal: number;
  docsDraft: number;
  docsInReview: number;
  docsLoading: boolean;
  deadlineCount: number;
  attentionLoading: boolean;
  alertCount: number;
  alertsLoading: boolean;
  complianceScore: number | null;
  activeAgents: number;
  agentSub: string;
  agentsLoading: boolean;
  mattersLoading: boolean;
}) {
  const {
    activeMatters,
    urgentMatters,
    totalMatters,
    pendingCount,
    pendingLoading,
    docsTotal,
    docsDraft,
    docsInReview,
    docsLoading,
    deadlineCount,
    attentionLoading,
    alertCount,
    alertsLoading,
    complianceScore,
    activeAgents,
    agentSub,
    agentsLoading,
    mattersLoading,
  } = props;

  return (
    <div className="grid grid-cols-2 gap-3 xl:grid-cols-4 2xl:grid-cols-7">
      <DashboardMetricCard
        label="Active Legal Matters"
        value={activeMatters}
        icon={Briefcase}
        sub={urgentMatters > 0 ? `${urgentMatters} high priority` : `${totalMatters} total`}
        href="/legai/matters"
        loading={mattersLoading}
      />
      <DashboardMetricCard
        label="Pending Approvals"
        value={pendingCount}
        icon={CircleDashed}
        sub="Awaiting human review"
        href="/legai/hitl"
        loading={pendingLoading}
      />
      <DashboardMetricCard
        label="Documents Managed"
        value={docsTotal}
        icon={FileText}
        sub={`${docsDraft} draft · ${docsInReview} review`}
        href="/legai/documents"
        loading={docsLoading}
      />
      <DashboardMetricCard
        label="Upcoming Deadlines"
        value={deadlineCount}
        icon={CalendarClock}
        sub="Next 8 days"
        href="/legai/matters/deadlines"
        loading={attentionLoading}
      />
      <DashboardMetricCard
        label="Open Regulatory Alerts"
        value={alertCount}
        icon={Bell}
        sub="Unacknowledged"
        href="/legai/monitor"
        loading={alertsLoading}
      />
      <DashboardMetricCard
        label="Compliance Score"
        value={complianceScore === null ? "—" : `${complianceScore}%`}
        icon={ShieldCheck}
        sub={complianceScore === null ? "Insufficient data" : "Derived from alerts/deadlines"}
        href="/legai/risk"
        loading={attentionLoading}
      />
      <DashboardMetricCard
        label="AI Agents Running"
        value={activeAgents}
        icon={Activity}
        sub={agentSub}
        href="/legai/agents"
        loading={agentsLoading}
      />
    </div>
  );
}

function MattersOverviewCard({
  matters,
  loading,
}: {
  matters: MatterSummary[];
  loading: boolean;
}) {
  return (
    <Card className="xl:col-span-2">
      <CardHeader>
        <CardHeaderRow
          title="Matters Overview"
          titleIcon={Briefcase}
          description="Active matters, status, priority and recent movement."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/matters">
                View all <ArrowRight className="size-3" />
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={5} />
        ) : matters.length === 0 ? (
          <EmptyState
            icon={Briefcase}
            title="No matters yet"
            description="Create your first matter to track cases, deadlines, documents and AI work."
            action="Create matter"
            actionHref="/legai/matters"
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th className="pb-2 pr-3 font-medium">Matter</th>
                  <th className="pb-2 pr-3 font-medium">Client</th>
                  <th className="pb-2 pr-3 font-medium">Status</th>
                  <th className="pb-2 pr-3 font-medium">Priority</th>
                  <th className="pb-2 font-medium">Updated</th>
                </tr>
              </thead>
              <tbody>
                {matters.map((m) => (
                  <tr key={m.id} className="border-b last:border-0 hover:bg-accent/30">
                    <td className="py-3 pr-3">
                      <Link href="/legai/matters" className="block min-w-0">
                        <p className="truncate font-medium text-foreground">{m.title}</p>
                        <p className="truncate text-xs text-muted-foreground">
                          {m.matterNumber}
                          {m._count ? ` · ${m._count.agentActions} AI actions` : ""}
                        </p>
                      </Link>
                    </td>
                    <td className="py-3 pr-3 text-muted-foreground">
                      <span className="block max-w-[180px] truncate">{m.client?.name ?? "—"}</span>
                    </td>
                    <td className="py-3 pr-3">
                      <StatusBadge value={m.status} />
                    </td>
                    <td className="py-3 pr-3">
                      <StatusBadge value={m.priority} />
                    </td>
                    <td className="py-3 whitespace-nowrap text-muted-foreground">
                      {formatDate(m.updatedAt)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function DeadlineCalendarCard({
  timeline,
  loading,
}: {
  timeline: Array<{ id: string; title: string; subtitle: string; when: string | null }>;
  loading: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <CardHeaderRow
          title="Deadline Calendar"
          titleIcon={CalendarClock}
          titleClassName="text-base"
          description="Upcoming court, contract and internal deadlines."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/matters/deadlines">
                <ArrowUpRight className="size-3" />
                <span className="sr-only">Deadlines</span>
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={4} />
        ) : timeline.length === 0 ? (
          <EmptyState
            icon={CalendarClock}
            title="No upcoming deadlines"
            description="Matter deadlines will appear here when available."
            className="py-8"
          />
        ) : (
          <div className="space-y-3">
            {timeline.slice(0, 6).map((item) => {
              const d = daysUntil(item.when);
              const tone = deadlineTone(d);
              return (
                <div key={item.id} className="flex items-start gap-3">
                  <div className="mt-0.5 flex size-9 shrink-0 flex-col items-center justify-center rounded-md border bg-muted/30 text-center">
                    <span className="text-[10px] leading-none text-muted-foreground">
                      {item.when
                        ? new Date(item.when).toLocaleDateString("en-MY", { month: "short" })
                        : "—"}
                    </span>
                    <span className="text-sm font-semibold leading-tight">
                      {item.when ? new Date(item.when).getDate() : "•"}
                    </span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{item.title}</p>
                    <p className="truncate text-xs text-muted-foreground">{item.subtitle}</p>
                    <div className="mt-1 flex items-center gap-2">
                      <div className="h-1.5 flex-1 rounded-full bg-muted">
                        <div
                          className={cn(
                            "h-1.5 rounded-full",
                            d !== null && d <= 3 ? "bg-amber-500" : "bg-primary/50",
                          )}
                          style={{ width: tone.width }}
                        />
                      </div>
                      <span className={cn("text-[11px] font-medium", tone.text)}>{tone.label}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function AgentActivityCard({
  agents,
  loading,
  hasAudit,
}: {
  agents: AgentActivityRow[];
  loading: boolean;
  hasAudit: boolean;
}) {
  return (
    <Card className="xl:col-span-2">
      <CardHeader>
        <CardHeaderRow
          title="AI Agent Activity"
          titleIcon={Activity}
          description="Execution status and recent runs from real audit records. Sensitive actions remain subject to human approval."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/agents">
                Agent center <ArrowRight className="size-3" />
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={5} />
        ) : (
          <div className="space-y-2">
            {agents.map((agent) => (
              <div key={agent.name} className="flex items-center gap-3 rounded-md border p-3">
                <div
                  className={cn(
                    "flex size-9 shrink-0 items-center justify-center rounded-md",
                    agent.count > 0 ? "bg-primary/10 text-primary" : "bg-muted text-muted-foreground",
                  )}
                >
                  <Bot className="size-4" aria-hidden />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <p className="truncate text-sm font-medium">{agent.name}</p>
                    <span
                      className={cn(
                        "inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-medium",
                        agent.count > 0
                          ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                          : "bg-muted text-muted-foreground",
                      )}
                    >
                      {agent.count > 0 ? "Active" : "Idle"}
                    </span>
                  </div>
                  <p className="truncate text-xs text-muted-foreground">
                    {humaniseKey(agent.lastAction)}
                    {agent.count > 0
                      ? ` · ${agent.count} recent action${agent.count === 1 ? "" : "s"}`
                      : ""}
                  </p>
                </div>
                <div className="hidden text-right sm:block">
                  <p className="text-xs text-muted-foreground">
                    {agent.at ? relativeTime(agent.at) : "No runs"}
                  </p>
                  <p className="text-[11px] text-muted-foreground">Human review when required</p>
                </div>
              </div>
            ))}
            {!hasAudit && (
              <p className="pt-1 text-xs text-muted-foreground">
                No agent audit records yet. Activity appears here when agents run.
              </p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function RegulatoryAlertsCard({
  alerts,
  loading,
}: {
  alerts: AlertSummary[];
  loading: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <CardHeaderRow
          title="Regulatory Alerts"
          titleIcon={Bell}
          titleClassName="text-base"
          description="Live alerts and attention signals."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/monitor">
                <ArrowUpRight className="size-3" />
                <span className="sr-only">Monitor</span>
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={4} />
        ) : alerts.length === 0 ? (
          <EmptyState
            icon={Bell}
            title="No open alerts"
            description="Regulatory and operational alerts will appear here."
            className="py-8"
          />
        ) : (
          <div className="space-y-2">
            {alerts.map((a) => (
              <div key={a.id} className="rounded-md border p-3">
                <div className="flex items-start justify-between gap-2">
                  <p className="min-w-0 truncate text-sm font-medium">{a.title}</p>
                  <StatusBadge value={a.severity} />
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {a.matter ? `${a.matter.matterNumber} · ${a.matter.title}` : "Workspace alert"}
                  {a.createdAt ? ` · ${relativeTime(a.createdAt)}` : ""}
                </p>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function RecentActivityCard({
  status,
  items,
  error,
  onRetry,
}: {
  status: string;
  items: ActivityItem[];
  error: unknown;
  onRetry: () => void;
}) {
  return (
    <Card className="xl:col-span-2">
      <CardHeader>
        <CardHeaderRow
          title="Recent Activity"
          titleIcon={History}
          description="Document, agent and workspace activity from audit records."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/history">
                View history <ArrowRight className="size-3" />
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        <DashboardStateBoundary
          status={status as never}
          data={items}
          isEmpty={(list) => list.length === 0}
          loading={<ListSkeleton rows={5} />}
          error={error as never}
          errorFallback={
            <div className="space-y-2 py-4 text-sm text-muted-foreground">
              <p>Could not load activity.</p>
              <Button size="sm" variant="outline" onClick={onRetry}>
                Retry
              </Button>
            </div>
          }
          empty={
            <EmptyState
              icon={History}
              title="No recent activity"
              description="Agent and workspace actions will be listed here as they happen."
              className="py-8"
            />
          }
        >
          {(list) => <RecentActivityFeed items={list} limit={8} />}
        </DashboardStateBoundary>
      </CardContent>
    </Card>
  );
}

function PendingApprovalsCard({
  pending,
  loading,
}: {
  pending: PendingAction[];
  loading: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <CardHeaderRow
          title="Pending Approvals"
          titleIcon={CircleDashed}
          titleClassName="text-base"
          description="AI actions awaiting human authorisation."
          action={
            <Button asChild variant="ghost" size="sm" className="gap-1 shrink-0">
              <Link href="/legai/hitl">
                <ArrowUpRight className="size-3" />
                <span className="sr-only">Open approvals</span>
              </Link>
            </Button>
          }
        />
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={4} />
        ) : pending.length === 0 ? (
          <div className="flex flex-col items-center gap-2 py-8 text-center">
            <div className="flex size-10 items-center justify-center rounded-full bg-muted">
              <CheckCircle2 className="size-5 text-green-600" aria-hidden />
            </div>
            <p className="text-sm font-medium">No pending approvals</p>
            <p className="text-xs text-muted-foreground">
              AI actions requiring review will appear here.
            </p>
          </div>
        ) : (
          <div className="space-y-2">
            {pending.map((a) => (
              <Link
                key={a.id}
                href="/legai/hitl"
                className="block rounded-md border p-3 transition-colors hover:bg-accent/40"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="min-w-0 truncate text-sm font-medium">{a.title}</p>
                  <span className="shrink-0 rounded-full border px-1.5 py-0.5 text-[10px] text-muted-foreground">
                    L{a.authLevel}
                  </span>
                </div>
                <p className="mt-1 truncate text-xs text-muted-foreground">
                  {a.agentName} · {a.actionType.replace(/_/g, " ")}
                  {a.matter ? ` · ${a.matter.matterNumber}` : ""}
                </p>
              </Link>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function SystemStatusCard({
  health,
  loading,
  hasQueueData,
}: {
  health: QueueHealth | null;
  loading: boolean;
  hasQueueData: boolean;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Server className="size-4 text-primary" /> System status
        </CardTitle>
        <CardDescription>Live queue health from the backend.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {loading ? (
          <ListSkeleton rows={3} />
        ) : !health ? (
          <p className="text-sm text-muted-foreground">
            Queue health unavailable. Check backend connectivity.
          </p>
        ) : (
          <>
            <div className="flex items-center gap-2 text-sm">
              <span
                className={cn(
                  "size-2 rounded-full",
                  health.status === "healthy" ? "bg-green-500" : "bg-amber-500",
                )}
                aria-hidden
              />
              <span className="font-medium">
                {health.status === "healthy" ? "Operational" : "Degraded"}
              </span>
              {health.timestamp && (
                <span className="text-xs text-muted-foreground">
                  · {formatDate(health.timestamp)}
                </span>
              )}
            </div>
            {hasQueueData ? (
              <div className="space-y-1.5">
                {Object.entries(health.queues)
                  .slice(0, 5)
                  .map(([name, q]) => (
                    <div
                      key={name}
                      className="flex items-center justify-between gap-2 text-xs"
                    >
                      <span className="truncate text-muted-foreground">{name}</span>
                      <span className="shrink-0 tabular-nums text-foreground">
                        {q.active ?? 0} active · {q.waiting ?? 0} waiting
                        {(q.failed ?? 0) > 0 ? (
                          <span className="text-destructive"> · {q.failed} failed</span>
                        ) : null}
                      </span>
                    </div>
                  ))}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">No queue metrics reported.</p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function CreditUsageCard({
  summary,
  status,
  error,
  onRetry,
  upgradeHref,
  onNavigateToUpgrade,
}: {
  summary: UsageSummary | null;
  status: "loading" | "error" | "success";
  error: { message?: string } | string | null;
  onRetry: () => void;
  upgradeHref?: string;
  onNavigateToUpgrade?: () => void;
}) {
  if (!summary) {
    return (
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <BarChart3 className="size-4 text-primary" /> Credit usage
          </CardTitle>
          <CardDescription>Allocation, consumption and trend.</CardDescription>
        </CardHeader>
        <CardContent className="py-6">
          <EmptyState
            icon={BarChart3}
            title="No credit usage data"
            description="Credit usage will appear here once your subscription is active."
            action="View pricing"
            actionHref={upgradeHref ?? "/pricing"}
            className="py-6"
          />
        </CardContent>
      </Card>
    );
  }
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <BarChart3 className="size-4 text-primary" /> Credit usage
        </CardTitle>
        <CardDescription>Allocation, consumption and trend.</CardDescription>
      </CardHeader>
      <CardContent>
        <CreditUsageDashboard
          summary={summary}
          status={status}
          onRetry={onRetry}
          error={error}
          upgradeHref={upgradeHref}
          onNavigateToUpgrade={onNavigateToUpgrade}
        />
      </CardContent>
    </Card>
  );
}

function RecentDocumentsCard({
  docs,
  loading,
}: {
  docs: DocumentSummary[];
  loading: boolean;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <FileText className="size-4 text-primary" /> Recent documents
        </CardTitle>
        <CardDescription>Latest document activity in this workspace.</CardDescription>
      </CardHeader>
      <CardContent>
        {loading ? (
          <ListSkeleton rows={4} />
        ) : docs.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No documents"
            description="Upload or generate a document to see it here."
            className="py-6"
          />
        ) : (
          <div className="space-y-2">
            {docs.slice(0, 5).map((d) => (
              <Link
                key={d.id}
                href="/legai/documents"
                className="flex items-center gap-3 rounded-md px-1 py-1.5 hover:bg-accent/40"
              >
                <FileText className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{d.title}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {DOC_TYPE_LABEL[d.docType] ?? d.docType} · v{d.version}
                  </p>
                </div>
                <StatusBadge value={d.status} />
              </Link>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function QuickActionsCard({
  t,
}: {
  t: (k: string, vars?: Record<string, unknown>, d?: string) => string;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Sparkles className="size-4 text-primary" /> Quick actions
        </CardTitle>
        <CardDescription>Common legal workflows.</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-2">
        {QUICK_ACTIONS.map((a) => {
          const Icon = a.icon;
          return (
            <Link
              key={a.href}
              href={a.href}
              className="flex items-center gap-3 rounded-md border p-3 transition-colors hover:bg-accent/40"
            >
              <div className="flex size-9 shrink-0 items-center justify-center rounded-md bg-muted">
                <Icon className="size-4 text-muted-foreground" aria-hidden />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{t(QUICK_ACTION_I18N[a.label].label, undefined, a.label)}</p>
                <p className="text-xs text-muted-foreground">{t(QUICK_ACTION_I18N[a.label].desc, undefined, a.desc)}</p>
              </div>
              <ArrowRight className="size-4 text-muted-foreground" aria-hidden />
            </Link>
          );
        })}
      </CardContent>
    </Card>
  );
}

// ─────────────────────────────────────────────────────────────
// Shared small components
// ─────────────────────────────────────────────────────────────

function CardHeaderRow({
  title,
  titleIcon: Icon,
  titleClassName,
  description,
  action,
}: {
  title: string;
  titleIcon: LucideIcon;
  titleClassName?: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-2">
      <div className="min-w-0">
        <CardTitle className={cn("flex items-center gap-2", titleClassName)}>
          <Icon className="size-4 text-primary" />
          {title}
        </CardTitle>
        <CardDescription>{description}</CardDescription>
      </div>
      {action}
    </div>
  );
}

function DashboardMetricCard({
  label,
  value,
  icon: Icon,
  sub,
  href,
  loading,
}: {
  label: string;
  value: number | string;
  icon: LucideIcon;
  sub?: string;
  href: string;
  loading?: boolean;
}) {
  return (
    <Link href={href}>
      <Card className="h-full transition-colors hover:border-primary/30">
        <CardContent className="flex items-start gap-3 p-4">
          <div className="rounded-md bg-primary/10 p-2 text-primary">
            <Icon className="size-4" aria-hidden />
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs text-muted-foreground">{label}</p>
            {loading ? (
              <Skeleton className="mt-1 h-6 w-16" />
            ) : (
              <p className="text-2xl font-semibold tracking-tight tabular-nums">{value}</p>
            )}
            {sub && <p className="mt-0.5 truncate text-[11px] text-muted-foreground">{sub}</p>}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}