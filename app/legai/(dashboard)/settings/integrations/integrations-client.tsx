"use client";

import * as React from "react";
import { useSearchParams } from "next/navigation";
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  Loader2,
  Mail,
  Plug,
  RefreshCw,
  Search,
  Settings2,
  Shield,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";
import { getToken } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { SettingsPage } from "../_components/settings-page";

type ProviderId = "google" | "microsoft" | "openai" | "anthropic";

type IntegrationStatus = {
  provider: ProviderId | string;
  connected: boolean;
  status: "disconnected" | "pending" | "connected" | "error" | "expired" | string;
  displayName?: string;
  account?: { email?: string | null; name?: string | null; id?: string | null } | null;
  grantedScopes?: string[];
  config?: Record<string, unknown>;
  hasApiKey?: boolean;
  lastConnectedAt?: string | null;
  lastSyncedAt?: string | null;
  lastTestedAt?: string | null;
  lastError?: string | null;
  capabilities?: string[];
};

type ProviderMeta = {
  id: ProviderId;
  name: string;
  description: string;
  category: "productivity" | "communication" | "storage" | "legal" | "payments";
  logo?: string;
  icon?: React.ReactNode;
  kind: "oauth" | "api_key";
};

const PROVIDERS: ProviderMeta[] = [
  {
    id: "google",
    name: "Google Workspace",
    description: "Gmail, Google Drive, and Google Calendar via real Google OAuth.",
    category: "productivity",
    logo: "/svg/google-drive-2026.svg",
    kind: "oauth",
  },
  {
    id: "microsoft",
    name: "Microsoft 365",
    description: "Outlook, OneDrive, and Microsoft Calendar via Microsoft Graph OAuth.",
    category: "productivity",
    logo: "/svg/microsoft.svg",
    kind: "oauth",
  },
  {
    id: "openai",
    name: "OpenAI",
    description: "Secure server-side OpenAI API integration for legal AI workflows.",
    category: "legal",
    logo: "/svg/openai.svg",
    kind: "api_key",
  },
  {
    id: "anthropic",
    name: "Anthropic Claude",
    description: "Secure server-side Anthropic Messages API integration for legal analysis.",
    category: "legal",
    logo: "/svg/anthropic.svg",
    kind: "api_key",
  },
];

const CATEGORIES = ["all", "productivity", "legal", "storage", "communication", "payments"] as const;

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getToken();
  const headers = new Headers(init?.headers || {});
  headers.set("Accept", "application/json");
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(path, { ...init, headers, cache: "no-store" });
  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    const message =
      (data && typeof data === "object" && (data.detail || data.error?.message || data.message)) ||
      `Request failed (${res.status})`;
    throw new Error(String(message));
  }
  return data as T;
}

function fmtDate(value?: string | null) {
  if (!value) return "Never";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString();
}

function statusBadge(status?: IntegrationStatus) {
  if (!status) return null;
  if (status.connected) {
    return (
      <Badge variant="outline" className="border-transparent bg-emerald-500/10 text-[10px] text-emerald-600 dark:text-emerald-400">
        Connected
      </Badge>
    );
  }
  if (status.status === "pending") {
    return <Badge variant="outline" className="border-transparent bg-amber-500/10 text-[10px] text-amber-600">Pending</Badge>;
  }
  if (status.status === "error" || status.status === "expired") {
    return <Badge variant="outline" className="border-transparent bg-red-500/10 text-[10px] text-red-600">{status.status}</Badge>;
  }
  return <Badge variant="outline" className="text-[10px]">Not connected</Badge>;
}

function GoogleConfigFields({
  value,
  onChange,
}: {
  value: Record<string, unknown>;
  onChange: (next: Record<string, unknown>) => void;
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable Gmail sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized Gmail synchronization.</p>
        </div>
        <Switch checked={Boolean(value.gmailSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, gmailSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable Drive sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized Drive metadata sync.</p>
        </div>
        <Switch checked={Boolean(value.driveSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, driveSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable Calendar sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized Calendar sync.</p>
        </div>
        <Switch checked={Boolean(value.calendarSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, calendarSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Allow sending email</Label>
          <p className="text-xs text-muted-foreground">Required before Gmail send endpoint can transmit messages.</p>
        </div>
        <Switch checked={Boolean(value.allowSendEmail ?? false)} onCheckedChange={(v) => onChange({ ...value, allowSendEmail: v })} />
      </div>
      <div className="space-y-2">
        <Label htmlFor="google-default-calendar">Default Calendar ID</Label>
        <Input id="google-default-calendar" value={String(value.defaultCalendarId ?? "primary")} onChange={(e) => onChange({ ...value, defaultCalendarId: e.target.value })} placeholder="primary" />
      </div>
    </div>
  );
}

function MicrosoftConfigFields({
  value,
  onChange,
}: {
  value: Record<string, unknown>;
  onChange: (next: Record<string, unknown>) => void;
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable Outlook sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized Outlook synchronization.</p>
        </div>
        <Switch checked={Boolean(value.mailSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, mailSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable OneDrive sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized OneDrive metadata sync.</p>
        </div>
        <Switch checked={Boolean(value.oneDriveSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, oneDriveSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Enable Calendar sync</Label>
          <p className="text-xs text-muted-foreground">Allow manual/authorized Microsoft Calendar sync.</p>
        </div>
        <Switch checked={Boolean(value.calendarSyncEnabled ?? true)} onCheckedChange={(v) => onChange({ ...value, calendarSyncEnabled: v })} />
      </div>
      <div className="flex items-center justify-between gap-4 rounded-md border p-3">
        <div>
          <Label>Allow sending email</Label>
          <p className="text-xs text-muted-foreground">Required before Outlook send endpoint can transmit messages.</p>
        </div>
        <Switch checked={Boolean(value.allowSendEmail ?? false)} onCheckedChange={(v) => onChange({ ...value, allowSendEmail: v })} />
      </div>
    </div>
  );
}

function ApiKeyConfigFields({
  provider,
  value,
  onChange,
}: {
  provider: ProviderId;
  value: Record<string, unknown>;
  onChange: (next: Record<string, unknown>) => void;
}) {
  const isOpenAI = provider === "openai";
  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor={`${provider}-api-key`}>API key {value.hasApiKey ? "(leave blank to keep existing)" : ""}</Label>
        <Input
          id={`${provider}-api-key`}
          type="password"
          autoComplete="off"
          placeholder={isOpenAI ? "sk-..." : "sk-ant-..."}
          value={String(value.apiKey ?? "")}
          onChange={(e) => onChange({ ...value, apiKey: e.target.value })}
        />
        <p className="text-xs text-muted-foreground">Stored encrypted server-side. Never returned to the browser.</p>
      </div>
      <div className="space-y-2">
        <Label htmlFor={`${provider}-model`}>Default model</Label>
        <Input
          id={`${provider}-model`}
          value={String(value.defaultModel ?? (isOpenAI ? "gpt-4.1-mini" : "claude-3-5-sonnet-latest"))}
          onChange={(e) => onChange({ ...value, defaultModel: e.target.value })}
          placeholder={isOpenAI ? "gpt-4.1-mini" : "claude-3-5-sonnet-latest"}
        />
      </div>
      {isOpenAI ? (
        <div className="space-y-2">
          <Label htmlFor="openai-embedding-model">Embedding model</Label>
          <Input
            id="openai-embedding-model"
            value={String(value.embeddingModel ?? "text-embedding-3-small")}
            onChange={(e) => onChange({ ...value, embeddingModel: e.target.value })}
            placeholder="text-embedding-3-small"
          />
        </div>
      ) : null}
      <div className="space-y-2">
        <Label htmlFor={`${provider}-base-url`}>Base URL (optional)</Label>
        <Input
          id={`${provider}-base-url`}
          value={String(value.baseUrl ?? (isOpenAI ? "https://api.openai.com/v1" : "https://api.anthropic.com/v1"))}
          onChange={(e) => onChange({ ...value, baseUrl: e.target.value })}
          placeholder={isOpenAI ? "https://api.openai.com/v1" : "https://api.anthropic.com/v1"}
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor={`${provider}-capabilities`}>Allowed capabilities (comma separated)</Label>
        <Textarea
          id={`${provider}-capabilities`}
          value={Array.isArray(value.allowedCapabilities) ? value.allowedCapabilities.join(", ") : String(value.allowedCapabilities ?? "")}
          onChange={(e) =>
            onChange({
              ...value,
              allowedCapabilities: e.target.value
                .split(",")
                .map((s) => s.trim())
                .filter(Boolean),
            })
          }
          placeholder={isOpenAI ? "summarize, contract_analysis, classification, drafting, extraction, qa, embeddings" : "summarize, contract_review, issue_identification, document_comparison, clause_extraction, structured_extraction"}
        />
      </div>
    </div>
  );
}

export function IntegrationsSettings() {
  const searchParams = useSearchParams();
  const [category, setCategory] = React.useState<(typeof CATEGORIES)[number]>("all");
  const [query, setQuery] = React.useState("");
  const [items, setItems] = React.useState<IntegrationStatus[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [busyKey, setBusyKey] = React.useState<string | null>(null);
  const [configProvider, setConfigProvider] = React.useState<ProviderMeta | null>(null);
  const [configValue, setConfigValue] = React.useState<Record<string, unknown>>({});
  const [detailsProvider, setDetailsProvider] = React.useState<ProviderMeta | null>(null);
  const [logs, setLogs] = React.useState<any[]>([]);
  const [logsLoading, setLogsLoading] = React.useState(false);

  const load = React.useCallback(async () => {
    setLoading(true);
    try {
      const data = await api<{ items: IntegrationStatus[] }>("/api/v1/integrations");
      setItems(data.items || []);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load integrations");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  React.useEffect(() => {
    const provider = searchParams.get("provider");
    const status = searchParams.get("status");
    const message = searchParams.get("message");
    if (!provider || !status) return;
    if (status === "connected") toast.success(`${provider}: ${message || "Connected"}`);
    else if (status === "error") toast.error(`${provider}: ${message || "Connection failed"}`);
    else toast.message(`${provider}: ${message || status}`);
    void load();
  }, [searchParams, load]);

  const byProvider = React.useMemo(() => {
    const map = new Map<string, IntegrationStatus>();
    for (const item of items) map.set(item.provider, item);
    return map;
  }, [items]);

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    return PROVIDERS.filter((p) => {
      if (category !== "all" && p.category !== category) return false;
      if (!q) return true;
      const status = byProvider.get(p.id);
      return `${p.name} ${p.description} ${status?.account?.email || ""} ${status?.status || ""}`.toLowerCase().includes(q);
    });
  }, [category, query, byProvider]);

  const run = async (key: string, fn: () => Promise<void>) => {
    setBusyKey(key);
    try {
      await fn();
    } finally {
      setBusyKey(null);
    }
  };

  const connect = async (meta: ProviderMeta) => {
    await run(`${meta.id}:connect`, async () => {
      try {
        if (meta.kind === "oauth") {
          const res = await api<{ authorizationUrl: string }>(`/api/v1/integrations/${meta.id}/connect`, {
            method: "POST",
            body: JSON.stringify({}),
          });
          window.location.assign(res.authorizationUrl);
          return;
        }
        setConfigProvider(meta);
        setConfigValue({ ...(byProvider.get(meta.id)?.config || {}), hasApiKey: byProvider.get(meta.id)?.hasApiKey });
      } catch (err) {
        toast.error(err instanceof Error ? err.message : `Failed to connect ${meta.name}`);
      }
    });
  };

  const disconnect = async (meta: ProviderMeta) => {
    if (!window.confirm(`Disconnect ${meta.name}? Stored credentials will be revoked/removed.`)) return;
    await run(`${meta.id}:disconnect`, async () => {
      try {
        await api(`/api/v1/integrations/${meta.id}/disconnect`, { method: "POST" });
        toast.success(`${meta.name} disconnected`);
        await load();
      } catch (err) {
        toast.error(err instanceof Error ? err.message : `Failed to disconnect ${meta.name}`);
      }
    });
  };

  const testConnection = async (meta: ProviderMeta) => {
    await run(`${meta.id}:test`, async () => {
      try {
        const res = await api<any>(`/api/v1/integrations/${meta.id}/test`, { method: "POST" });
        toast.success(`${meta.name} connection OK`);
        if (res?.gmailProfile?.emailAddress) toast.message(`Gmail: ${res.gmailProfile.emailAddress}`);
        if (res?.profile?.mail || res?.profile?.userPrincipalName) toast.message(`Microsoft: ${res.profile.mail || res.profile.userPrincipalName}`);
        if (res?.modelCount !== undefined) toast.message(`${meta.name}: ${res.modelCount} models available`);
        await load();
      } catch (err) {
        toast.error(err instanceof Error ? err.message : `Failed to test ${meta.name}`);
        await load();
      }
    });
  };

  const sync = async (meta: ProviderMeta) => {
    await run(`${meta.id}:sync`, async () => {
      try {
        const body = meta.id === "google" ? { all: true, gmail: true, drive: true, calendar: true } : meta.id === "microsoft" ? { all: true, mail: true, onedrive: true, calendar: true } : {};
        const res = await api<any>(`/api/v1/integrations/${meta.id}/sync`, { method: "POST", body: JSON.stringify(body) });
        toast.success(`${meta.name} sync completed`);
        if (res?.modelCount !== undefined) toast.message(`Models available: ${res.modelCount}`);
        await load();
      } catch (err) {
        toast.error(err instanceof Error ? err.message : `Failed to sync ${meta.name}`);
        await load();
      }
    });
  };

  const openConfigure = async (meta: ProviderMeta) => {
    const status = byProvider.get(meta.id);
    setConfigProvider(meta);
    setConfigValue({ ...(status?.config || {}), hasApiKey: status?.hasApiKey, apiKey: "" });
  };

  const saveConfig = async () => {
    if (!configProvider) return;
    const meta = configProvider;
    await run(`${meta.id}:configure`, async () => {
      try {
        const payload = { ...configValue };
        if (!payload.apiKey) delete payload.apiKey; // don't send empty secret
        delete payload.hasApiKey;
        const res = await api<any>(`/api/v1/integrations/${meta.id}/configure`, { method: "PUT", body: JSON.stringify(payload) });
        toast.success(`${meta.name} configuration saved`);
        if (res?.status === "connected" || res?.ok) {
          setConfigProvider(null);
        }
        await load();
      } catch (err) {
        toast.error(err instanceof Error ? err.message : `Failed to configure ${meta.name}`);
      }
    });
  };

  const openDetails = async (meta: ProviderMeta) => {
    setDetailsProvider(meta);
    setLogs([]);
    setLogsLoading(true);
    try {
      const res = await api<{ items: any[] }>(`/api/v1/integrations/${meta.id}/logs?limit=50`);
      setLogs(res.items || []);
    } catch (err) {
      // not fatal
      setLogs([]);
    } finally {
      setLogsLoading(false);
    }
  };

  return (
    <SettingsPage
      title="Integrations"
      description="Real provider connections for Google Workspace, Microsoft 365, OpenAI, and Anthropic."
    >
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-0 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search integrations"
            className="pl-9"
            aria-label="Search integrations"
          />
        </div>
        <Tabs value={category} onValueChange={(v) => setCategory(v as typeof category)}>
          <TabsList className="h-auto flex-wrap justify-start gap-1 bg-transparent p-0">
            {CATEGORIES.map((c) => (
              <TabsTrigger
                key={c}
                value={c}
                className="rounded-full border border-border/60 capitalize data-[state=active]:bg-primary data-[state=active]:text-primary-foreground"
              >
                {c}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
        <Button variant="outline" size="sm" onClick={() => void load()} disabled={loading}>
          <RefreshCw className={`mr-2 size-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      {loading ? (
        <Card className="flex items-center gap-2 p-8 text-sm text-muted-foreground">
          <Loader2 className="size-4 animate-spin" /> Loading integration status...
        </Card>
      ) : filtered.length === 0 ? (
        <Card className="p-8 text-center text-sm text-muted-foreground">No integrations match.</Card>
      ) : (
        <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
          {filtered.map((meta) => {
            const status = byProvider.get(meta.id);
            const connected = Boolean(status?.connected);
            const busy = (suffix: string) => busyKey === `${meta.id}:${suffix}`;
            const anyBusy = busyKey?.startsWith(`${meta.id}:`);
            return (
              <Card key={meta.id} className="flex flex-col gap-4 p-4">
                <div className="flex items-start gap-3">
                  {meta.logo ? (
                    <div className="flex size-10 shrink-0 items-center justify-center overflow-hidden rounded-md bg-muted p-1.5">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img src={meta.logo} alt={`${meta.name} logo`} className="size-full object-contain" loading="lazy" />
                    </div>
                  ) : (
                    <div className="flex size-10 shrink-0 items-center justify-center rounded-md bg-muted p-2 text-muted-foreground">
                      {meta.icon || <Plug className="size-4" />}
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="truncate text-sm font-medium">{meta.name}</p>
                      {statusBadge(status)}
                      <Badge variant="outline" className="text-[10px]">{meta.kind === "oauth" ? "OAuth" : "API key"}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">{meta.description}</p>
                  </div>
                </div>

                <div className="grid gap-2 rounded-md bg-muted/30 p-3 text-xs">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-muted-foreground">Account</span>
                    <span className="truncate font-medium">{status?.account?.email || status?.account?.name || (status?.hasApiKey ? "API key configured" : "Not connected")}</span>
                  </div>
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-muted-foreground">Last tested</span>
                    <span>{fmtDate(status?.lastTestedAt)}</span>
                  </div>
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-muted-foreground">Last sync</span>
                    <span>{fmtDate(status?.lastSyncedAt)}</span>
                  </div>
                  <div className="flex items-start justify-between gap-3">
                    <span className="text-muted-foreground">Permissions / capabilities</span>
                    <span className="max-w-[65%] text-right text-muted-foreground">
                      {(status?.grantedScopes?.length ? status.grantedScopes : status?.capabilities || []).slice(0, 4).join(", ") || "—"}
                      {(status?.grantedScopes?.length || status?.capabilities?.length || 0) > 4 ? "…" : ""}
                    </span>
                  </div>
                  {status?.lastError ? (
                    <div className="flex items-start gap-2 rounded border border-red-500/20 bg-red-500/5 p-2 text-red-700 dark:text-red-400">
                      <XCircle className="mt-0.5 size-3.5 shrink-0" />
                      <span className="break-words">{status.lastError}</span>
                    </div>
                  ) : null}
                </div>

                <div className="mt-auto flex flex-wrap gap-2">
                  {connected ? (
                    <>
                      <Button size="sm" variant="outline" onClick={() => void openConfigure(meta)} disabled={!!anyBusy}>
                        <Settings2 className="mr-1.5 size-3.5" /> Configure
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void testConnection(meta)} disabled={!!anyBusy}>
                        {busy("test") ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <CheckCircle2 className="mr-1.5 size-3.5" />}
                        Test connection
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void sync(meta)} disabled={!!anyBusy}>
                        {busy("sync") ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <RefreshCw className="mr-1.5 size-3.5" />}
                        Sync
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => void openDetails(meta)} disabled={!!anyBusy}>
                        Logs
                      </Button>
                      <Button size="sm" variant="ghost" className="text-muted-foreground" onClick={() => void disconnect(meta)} disabled={!!anyBusy}>
                         {busy("disconnect") ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <XCircle className="mr-1.5 size-3.5" />}
                        Disconnect
                      </Button>
                    </>
                  ) : (
                    <>
                      <Button size="sm" variant="outline" onClick={() => void connect(meta)} disabled={!!anyBusy}>
                        {busy("connect") ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <Plug className="mr-1.5 size-3.5" />}
                        {meta.kind === "oauth" ? "Connect" : "Configure"}
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => void openConfigure(meta)} disabled={!!anyBusy}>
                        Settings
                      </Button>
                    </>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Dialog open={!!configProvider} onOpenChange={(o) => !o && setConfigProvider(null)}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Configure {configProvider?.name}</DialogTitle>
            <DialogDescription>
              {configProvider?.kind === "oauth"
                ? "Manage non-secret provider settings. OAuth tokens are stored encrypted server-side."
                : "Store provider credentials securely on the server and configure allowed model/capabilities."}
            </DialogDescription>
          </DialogHeader>

          {configProvider?.id === "google" ? (
            <GoogleConfigFields value={configValue} onChange={setConfigValue} />
          ) : configProvider?.id === "microsoft" ? (
            <MicrosoftConfigFields value={configValue} onChange={setConfigValue} />
          ) : configProvider ? (
            <ApiKeyConfigFields provider={configProvider.id} value={configValue} onChange={setConfigValue} />
          ) : null}

          <DialogFooter>
            <Button variant="ghost" onClick={() => setConfigProvider(null)}>Cancel</Button>
            <Button onClick={() => void saveConfig()} disabled={!!busyKey}>
              {busyKey?.endsWith(":configure") ? <Loader2 className="mr-2 size-4 animate-spin" /> : null}
              Save configuration
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={!!detailsProvider} onOpenChange={(o) => !o && setDetailsProvider(null)}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>{detailsProvider?.name} activity</DialogTitle>
            <DialogDescription>Recent integration audit events and connection history.</DialogDescription>
          </DialogHeader>
          <div className="max-h-[60vh] space-y-2 overflow-auto">
            {logsLoading ? (
              <div className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" /> Loading logs...</div>
            ) : logs.length === 0 ? (
              <p className="text-sm text-muted-foreground">No audit events yet.</p>
            ) : (
              logs.map((log) => (
                <div key={log.id} className="rounded-md border p-3 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="outline">{log.action}</Badge>
                    <span className={log.status === "ok" ? "text-emerald-600" : "text-red-600"}>{log.status}</span>
                    <span className="text-muted-foreground">{fmtDate(log.createdAt)}</span>
                  </div>
                  {log.details && Object.keys(log.details).length > 0 ? (
                    <pre className="mt-2 overflow-auto whitespace-pre-wrap text-[11px] text-muted-foreground">{JSON.stringify(log.details, null, 2)}</pre>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </DialogContent>
      </Dialog>
    </SettingsPage>
  );
}
