"use client";
import * as React from "react";
import { IntegrationGrid, type Integration } from "@/components/automation";
import { toast } from "sonner";
import { getToken } from "@/lib/auth";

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

type IntegrationStatus = {
  provider: string;
  connected: boolean;
  status: string;
  displayName?: string;
  account?: { email?: string | null; name?: string | null; id?: string | null } | null;
  grantedScopes?: string[];
  lastError?: string | null;
};

const PROVIDER_LABELS: Record<string, { name: string; description: string; category: Integration["category"]; logoUrl?: string }> = {
  google: { name: "Google Workspace", description: "Gmail, Drive, and Calendar via OAuth.", category: "storage", logoUrl: "/svg/google-drive-2026.svg" },
  microsoft: { name: "Microsoft 365", description: "Outlook, OneDrive, and Calendar via Microsoft Graph OAuth.", category: "storage", logoUrl: "/svg/microsoft.svg" },
  openai: { name: "OpenAI", description: "Server-side OpenAI API integration for legal AI workflows.", category: "legal", logoUrl: "/svg/openai.svg" },
  anthropic: { name: "Anthropic Claude", description: "Server-side Anthropic Messages API integration for legal analysis.", category: "legal", logoUrl: "/svg/anthropic.svg" },
};

export function IntegrationsPage() {
  const [items, setItems] = React.useState<Integration[]>([]);
  const [loading, setLoading] = React.useState(true);

  const load = React.useCallback(async () => {
    setLoading(true);
    try {
      const data = await api<{ items: IntegrationStatus[] }>("/api/v1/integrations");
      const mapped: Integration[] = (data.items || []).map((s) => {
        const label = PROVIDER_LABELS[s.provider] ?? { name: s.provider, description: "Connect this service.", category: "custom" as Integration["category"] };
        return {
          id: s.provider,
          name: s.displayName ?? label.name,
          description: label.description,
          category: label.category,
          connected: Boolean(s.connected),
          logoUrl: label.logoUrl,
        };
      });
      setItems(mapped);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load integrations");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const run = async (key: string, fn: () => Promise<void>) => {
    try {
      await fn();
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : `Request failed`);
    }
  };

  if (loading) {
    return (
      <div className="flex h-full flex-col items-center justify-center">
        <p className="text-sm text-muted-foreground">Loading integrations…</p>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <h1 className="text-lg font-semibold">Integrations</h1>
        <p className="text-xs text-muted-foreground">Connect services your workflows can use as steps.</p>
      </header>
      <div className="p-4 lg:p-6">
        <IntegrationGrid
          integrations={items}
          onConnect={(i) => {
            run(`${i.id}:connect`, async () => {
              await api(`/api/v1/integrations/${i.id}/connect`, { method: "POST", body: JSON.stringify({}) });
              toast.success(`${i.name} connected`);
            });
          }}
          onDisconnect={(i) => {
            if (!window.confirm(`Disconnect ${i.name}?`)) return;
            run(`${i.id}:disconnect`, async () => {
              await api(`/api/v1/integrations/${i.id}/disconnect`, { method: "POST" });
              toast.message(`${i.name} disconnected`);
            });
          }}
          onConfigure={(i) => {
            toast.message(`Configure ${i.name} — open Integrations settings.`);
          }}
        />
      </div>
    </div>
  );
}
