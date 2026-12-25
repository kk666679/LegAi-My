"use client";

import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  type UseMutationOptions,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { getToken } from "@/lib/auth";

type UnknownRecord = Record<string, unknown>;

interface FastApiEndpoint {
  path: string;
  method: "GET" | "POST" | "PATCH" | "DELETE";
}

function asRecord(input: unknown): UnknownRecord {
  return input && typeof input === "object" && !Array.isArray(input) ? (input as UnknownRecord) : {};
}
function asString(v: unknown): string | undefined {
  return typeof v === "string" && v.length > 0 ? v : undefined;
}
function pickId(input: unknown, ...keys: string[]): string | undefined {
  if (typeof input === "string") return input;
  const r = asRecord(input);
  for (const k of keys) {
    const v = asString(r[k]);
    if (v) return v;
  }
  return undefined;
}

function resolveFastApiEndpoint(namespace: string, procedure: string, input?: unknown): FastApiEndpoint {
  const r = asRecord(input);
  const matterId = pickId(input, "matterId", "matter_id", "id");
  const docId = pickId(r.documentId ?? r.docId ?? r.doc_id ?? (namespace === "documents" && procedure === "getById" ? input : undefined));
  const approvalId = pickId(input, "approvalId", "id");
  const runId = pickId(input, "runId", "run_id", "id");

  if (namespace === "auth") {
    if (procedure === "login") return { path: "/v1/auth/login", method: "POST" };
    if (procedure === "signup") return { path: "/v1/auth/signup", method: "POST" };
    if (procedure === "register") return { path: "/v1/auth/register", method: "POST" };
    if (procedure === "me") return { path: "/v1/auth/me", method: "GET" };
    if (procedure === "listUsers") return { path: "/v1/auth/users", method: "GET" };
    if (procedure === "setRole") {
      const userId = pickId(input, "userId", "id");
      if (userId) return { path: `/v1/auth/users/${userId}/role`, method: "PATCH" };
    }
  }

  if (namespace === "matters") {
    if (procedure === "list") return { path: "/v1/matters", method: "GET" };
    if (procedure === "create") return { path: "/v1/matters", method: "POST" };
    if (procedure === "stats") return { path: "/v1/matters/stats", method: "GET" };
    if (procedure === "getAttentionRequired" || procedure === "attention") return { path: "/v1/matters/attention", method: "GET" };
    if (procedure === "getById" && matterId) return { path: `/v1/matters/${matterId}`, method: "GET" };
    if (procedure === "update" && matterId) return { path: `/v1/matters/${matterId}`, method: "PATCH" };
    if (procedure === "getStats" && matterId) return { path: `/v1/matters/${matterId}/stats`, method: "GET" };
    if (procedure === "getTimeline" && matterId) return { path: `/v1/matters/${matterId}/timeline`, method: "GET" };
    if (procedure === "addEvent" && matterId) return { path: `/v1/matters/${matterId}/events`, method: "POST" };
    if (procedure === "getRiskScores" && matterId) return { path: `/v1/matters/${matterId}/risk-scores`, method: "GET" };
    if (procedure === "getAlerts" && matterId) return { path: `/v1/matters/${matterId}/alerts`, method: "GET" };
  }

  if (namespace === "documents") {
    if ((procedure === "list" || procedure === "getByMatter") && matterId) return { path: `/v1/matters/${matterId}/documents`, method: "GET" };
    if ((procedure === "list" || procedure === "getByMatter") && !matterId) return { path: "/v1/documents", method: "GET" };
    if (procedure === "stats" && !matterId) return { path: "/v1/documents/stats", method: "GET" };
    if ((procedure === "create" || procedure === "upload") && matterId) return { path: `/v1/matters/${matterId}/documents`, method: "POST" };
    if (procedure === "getById" && matterId && docId) return { path: `/v1/matters/${matterId}/documents/${docId}`, method: "GET" };
    if (procedure === "getById" && !matterId && docId) return { path: `/v1/documents/${docId}`, method: "GET" };
    if (procedure === "delete" && matterId && docId) return { path: `/v1/matters/${matterId}/documents/${docId}`, method: "DELETE" };
    if ((procedure === "status" || procedure === "getStatus") && matterId && docId) return { path: `/v1/matters/${matterId}/documents/${docId}/status`, method: "GET" };
  }

  if (namespace === "hitl") {
    if (procedure === "listAll" || procedure === "list") return { path: "/v1/approvals", method: "GET" };
    if (procedure === "stats") return { path: "/v1/approvals/stats", method: "GET" };
    if (procedure === "getById" && approvalId) return { path: `/v1/approvals/${approvalId}`, method: "GET" };
    if (procedure === "listPending" && matterId) return { path: `/v1/matters/${matterId}/approvals`, method: "GET" };
    if (procedure === "approve" && approvalId) return { path: `/v1/approvals/${approvalId}/approve`, method: "POST" };
    if (procedure === "reject" && approvalId) return { path: `/v1/approvals/${approvalId}/reject`, method: "POST" };
  }

  if (namespace === "contracts") {
    if (procedure === "list") return { path: "/v1/contracts", method: "GET" };
    if (procedure === "stats") return { path: "/v1/contracts/stats", method: "GET" };
    if (procedure === "getExpiringContracts") return { path: "/v1/contracts/expiring", method: "GET" };
    if (procedure === "create") return { path: "/v1/contracts", method: "POST" };
    if (procedure === "getById" && matterId) return { path: `/v1/contracts/${matterId}`, method: "GET" };
    if (procedure === "analyzeWithAI" && matterId) return { path: `/v1/contracts/${matterId}/analyze`, method: "POST" };
  }

  if (namespace === "debate") {
    if (procedure === "list") return { path: "/v1/debate", method: "GET" };
    if (procedure === "start") return { path: "/v1/debate", method: "POST" };
    if (procedure === "getById") {
      const debateId = pickId(input, "jobId", "id");
      if (debateId) return { path: `/v1/debate/${debateId}`, method: "GET" };
    }
  }

  if (namespace === "research") {
    if (procedure === "search") return { path: "/v1/research/search", method: "POST" };
  }

  if (namespace === "drafting") {
    if (procedure === "quality") return { path: "/v1/drafting/quality", method: "POST" };
    if (procedure === "listEvidence") return { path: "/v1/drafting/evidence", method: "GET" };
    if (procedure === "listCitations") return { path: "/v1/drafting/citations", method: "GET" };
  }

  if (namespace === "provider") {
    if (procedure === "listKeys") return { path: "/v1/providers", method: "GET" };
    if (procedure === "addKey") return { path: "/v1/providers", method: "POST" };
    if (procedure === "deleteKey") {
      const keyId = pickId(input, "keyId", "id");
      if (keyId) return { path: `/v1/providers/${keyId}`, method: "DELETE" };
    }
    if (procedure === "setActive") {
      const keyId = pickId(input, "keyId", "id");
      if (keyId) return { path: `/v1/providers/${keyId}/active`, method: "POST" };
    }
  }

  if (namespace === "agents") {
    if ((procedure === "retrieve" || procedure === "search") && matterId) return { path: `/v1/matters/${matterId}/search`, method: "POST" };
    if (procedure === "rag" && matterId) return { path: `/v1/matters/${matterId}/rag/query`, method: "POST" };
    if ((procedure === "run" || procedure === "start") && matterId) {
      const agentType = asString(r.agentType) || asString(r.agent_type) || "legal-analyse";
      return { path: `/v1/matters/${matterId}/agents/${encodeURIComponent(agentType)}/run`, method: "POST" };
    }
    if ((procedure === "runStatus" || procedure === "getRun" || procedure === "debateStatus") && runId) return { path: `/v1/agent-runs/${runId}`, method: "GET" };
  }

  throw new Error(`Not connected: ${namespace}.${procedure} has no FastAPI endpoint mapped.`);
}

function normalize(namespace: string, procedure: string, data: unknown): unknown {
  const r = asRecord(data);
  // Unwrap {success,data} envelope if present.
  const payload = r.success === true && "data" in r ? r.data : data;
  const p = asRecord(payload);

  if (namespace === "matters") {
    if (procedure === "list") {
      const items = Array.isArray(payload) ? payload : Array.isArray(r.matters) ? r.matters : Array.isArray(p.items) ? p.items : [];
      return {
        matters: items,
        nextCursor: (r.next_cursor ?? r.nextCursor ?? p.next_cursor ?? null) as string | null,
        hasMore: Boolean(r.has_more ?? r.hasMore ?? p.has_more ?? false),
        total: (r.total ?? p.total ?? items.length) as number,
      };
    }
    if (procedure === "getById" || procedure === "create" || procedure === "update") {
      return payload;
    }
    if (procedure === "stats" || procedure === "getStats") {
      const byStatus = (p.by_status ?? p.byStatus ?? {}) as Record<string, number>;
      const byPriority = (p.by_priority ?? p.byPriority ?? {}) as Record<string, number>;
      const byType = (p.by_type ?? p.byType ?? {}) as Record<string, number>;
      return { total: Number(p.total ?? 0), byStatus, byPriority, byType, ...p, by_status: byStatus, by_priority: byPriority };
    }
    if (procedure === "getAttentionRequired" || procedure === "attention") {
      return {
        overdue: Array.isArray(p.overdue) ? p.overdue : [],
        deadlineSoon: Array.isArray(p.deadline_soon) ? p.deadline_soon : Array.isArray(p.deadlineSoon) ? p.deadlineSoon : [],
        pendingApprovals: Array.isArray(p.pending_approvals) ? p.pending_approvals : Array.isArray(p.pendingApprovals) ? p.pendingApprovals : [],
        highRisk: Array.isArray(p.high_risk) ? p.high_risk : Array.isArray(p.highRisk) ? p.highRisk : [],
      };
    }
    if (procedure === "getTimeline") {
      const items = Array.isArray(payload) ? payload : Array.isArray(p.items) ? p.items : [];
      return items.map((e: any) => ({
        ...e,
        eventDate: e.event_date ?? e.eventDate,
        eventType: e.event_type ?? e.eventType,
        actorId: e.actor_id ?? e.actorId,
        matterId: e.matter_id ?? e.matterId,
      }));
    }
    if (procedure === "getRiskScores") {
      if (Array.isArray(payload)) return payload;
      if (Array.isArray(p.items)) return p.items;
      if (p && p.available === false) return { available: false, items: [], reason: p.reason ?? "Risk scoring service not configured" };
      return [];
    }
    if (procedure === "getAlerts") {
      const items = Array.isArray(payload) ? payload : Array.isArray(p.items) ? p.items : [];
      return items;
    }
  }

  if (namespace === "documents") {
    const normDoc = (d: any) => ({
      ...d,
      matterId: d.matterId ?? d.matter_id,
      matter_id: d.matter_id ?? d.matterId,
      docType: d.docType ?? d.doc_type,
      doc_type: d.doc_type ?? d.docType,
      title: d.title ?? d.filename ?? d.name,
      name: d.name ?? d.filename ?? d.title,
      createdAt: d.createdAt ?? d.created_at,
      updatedAt: d.updatedAt ?? d.updated_at ?? d.createdAt ?? d.created_at,
      status: d.status ?? (d.meta?.status ?? 'uploaded'),
      progress: typeof d.progress === 'number' ? d.progress : (d.status === 'completed' ? 100 : d.status === 'failed' ? 100 : 0),
      error: d.error ?? d.meta?.error ?? null,
      chunkCount: d.chunkCount ?? d.chunk_count ?? d.meta?.chunk_count ?? 0,
      hasEmbeddings: d.hasEmbeddings ?? d.has_embeddings ?? d.meta?.has_embeddings ?? false,
    });
    if (procedure === "list" || procedure === "getByMatter") {
      const items = (Array.isArray(payload) ? payload : Array.isArray(r.documents) ? r.documents : Array.isArray(p.items) ? p.items : []).map(normDoc);
      return { documents: items, total: r.count ?? r.total ?? p.total ?? items.length, nextCursor: r.nextCursor ?? p.nextCursor ?? null, hasMore: Boolean(r.hasMore ?? p.hasMore ?? false) };
    }
    if (["getById", "create", "upload", "status", "getStatus"].includes(procedure)) {
      return normDoc(payload ?? {});
    }
  }

  if (namespace === "hitl") {
    if (procedure === "listAll" || procedure === "list" || procedure === "listPending") {
      const items = Array.isArray(payload) ? payload : Array.isArray(r.actions) ? r.actions : Array.isArray(r.approvals) ? r.approvals : Array.isArray(p.items) ? p.items : [];
      return { actions: items, items, total: r.count ?? p.total ?? items.length, nextCursor: r.nextCursor ?? null, hasMore: Boolean(r.hasMore) };
    }
  }

  if (namespace === "contracts") {
    if (procedure === "list") {
      const items = Array.isArray(p.contracts) ? p.contracts : [];
      return { contracts: items, items, total: Number(p.total ?? items.length) };
    }
    if (procedure === "stats") return payload;
    if (procedure === "getExpiringContracts") {
      return Array.isArray(p.contracts) ? p.contracts : [];
    }
  }

  if (namespace === "debate") {
    if (procedure === "list") {
      const items = Array.isArray(p.debates) ? p.debates : [];
      return { debates: items, items, total: Number(p.total ?? items.length) };
    }
  }

  if (namespace === "provider") {
    if (procedure === "listKeys") {
      const keys = Array.isArray(p.keys) ? p.keys : [];
      return { keys, items: keys };
    }
  }

  if (namespace === "drafting") {
    return payload;
  }

  return payload;
}

async function restRequest(namespace: string, procedure: string, input?: unknown): Promise<unknown> {
  // Explicit unsupported active modules: fail clearly (gated by UI).
  const unsupported = new Set(["clients", "billing", "analytics", "automations", "workflows"]);
  if (unsupported.has(namespace)) {
    throw new Error(`Not connected: ${namespace}.${procedure} is not implemented by the FastAPI plugin.`);
  }

  const r = asRecord(input);

  // Multipart upload: browser FormData -> Next relay -> FastAPI.
  if (namespace === "documents" && (procedure === "create" || procedure === "upload")) {
    const matterId = pickId(input, "matterId", "matter_id");
    if (!matterId) throw new Error("matterId is required for document upload");
    const form = new FormData();
    const file = (r.file as any) ?? (r.document as any);
    if (!(file instanceof File) && !(typeof Blob !== "undefined" && file instanceof Blob)) {
      throw new Error("file is required for document upload");
    }
    form.append("file", file as Blob, (file as File).name || "upload.bin");
    const qs = new URLSearchParams();
    for (const k of ["jurisdiction", "language", "doc_type", "docType"]) {
      const v = r[k];
      if (v) qs.set(k === "docType" ? "doc_type" : k, String(v));
    }
    const token = getToken();
    const res = await fetch(`/api/v1/matters/${matterId}/documents${qs.toString() ? `?${qs}` : ""}`, {
      method: "POST",
      headers: { ...(token ? { authorization: `Bearer ${token}` } : {}) },
      body: form,
    });
    const text = await res.text();
    let data: unknown = null;
    if (text) { try { data = JSON.parse(text); } catch { data = text; } }
    if (!res.ok) {
      const msg = (typeof data === "object" && data && ((data as any).detail || (data as any).message || (data as any).error?.message)) || `Upload failed (${res.status})`;
      throw new Error(String(msg));
    }
    return normalize(namespace, procedure, data);
  }

  const endpoint = resolveFastApiEndpoint(namespace, procedure, input);
  let path = `/api/v1${endpoint.path.replace(/^\/v1/, "")}`;
  let body: string | undefined;

  if (endpoint.method === "GET") {
    const search = new URLSearchParams();
    for (const [key, value] of Object.entries(r)) {
      if (value === undefined || value === null || value === "") continue;
      // Don't send path ids as query params.
      if (["id", "matterId", "matter_id", "documentId", "docId", "doc_id", "approvalId", "runId", "run_id"].includes(key)) continue;
      search.set(key, String(value));
    }
    const qs = search.toString();
    if (qs) path += `?${qs}`;
  } else {
    // For mutations, pass body minus path-only ids where appropriate.
    const bodyObj: UnknownRecord = { ...r };
    // matter create/update: map camelCase fields server accepts.
    if (namespace === "matters" && (procedure === "create" || procedure === "update" || procedure === "addEvent")) {
      if ("matterType" in bodyObj && !("matter_type" in bodyObj)) bodyObj.matter_type = bodyObj.matterType;
      if ("caseNumber" in bodyObj && !("case_number" in bodyObj)) bodyObj.case_number = bodyObj.caseNumber;
      if ("assignedTo" in bodyObj && !("assigned_to" in bodyObj)) bodyObj.assigned_to = bodyObj.assignedTo;
      if ("deadlineAt" in bodyObj && !("deadline_at" in bodyObj)) bodyObj.deadline_at = bodyObj.deadlineAt;
      if ("eventDate" in bodyObj && !("event_date" in bodyObj)) bodyObj.event_date = bodyObj.eventDate;
      if ("eventType" in bodyObj && !("event_type" in bodyObj)) bodyObj.event_type = bodyObj.eventType;
    }
    // Don't send identifiers that are only path params.
    for (const k of ["id", "matterId", "matter_id", "documentId", "docId", "doc_id", "approvalId", "runId", "run_id"]) {
      // keep id in body only when it's not the path selector for this call
      if (procedure === "update" && k === "id") delete bodyObj[k];
    }
    body = JSON.stringify(bodyObj);
  }

  const token = getToken();
  const response = await fetch(path, {
    method: endpoint.method,
    headers: {
      "content-type": "application/json",
      ...(token ? { authorization: `Bearer ${token}` } : {}),
    },
    body,
  });

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try { data = JSON.parse(text); } catch { data = text; }
  }

  if (!response.ok) {
    const msg =
      (typeof data === "object" && data && ("detail" in (data as any)) && String((data as any).detail)) ||
      (typeof data === "object" && data && ("message" in (data as any)) && String((data as any).message)) ||
      (typeof data === "object" && data && (data as any).error?.message) ||
      `Request failed (${response.status})`;
    throw new Error(msg);
  }
  return normalize(namespace, procedure, data);
}

function procedureProxy(namespace: string): UnknownRecord {
  return new Proxy({}, {
    get(_target, procedureKey: string) {
      if (typeof procedureKey !== "string") return undefined;
      return {
        useQuery(input?: unknown, options?: UseQueryOptions<unknown>) {
          return useQuery({
            ...(options as any),
            queryKey: [namespace, procedureKey, input],
            queryFn: () => restRequest(namespace, procedureKey, input),
          } as any);
        },
        useInfiniteQuery(input?: unknown, options?: Record<string, unknown>) {
          return useInfiniteQuery({
            initialPageParam: undefined,
            ...(options as any),
            queryKey: [namespace, procedureKey, input],
            queryFn: ({ pageParam }: { pageParam?: unknown }) =>
              restRequest(namespace, procedureKey, { ...(asRecord(input)), cursor: pageParam }),
            getNextPageParam: (lastPage: unknown) => (asRecord(lastPage).nextCursor as string | null | undefined) ?? undefined,
          } as any);
        },
        useMutation(options?: UseMutationOptions<unknown, Error, unknown>) {
          return useMutation({
            ...(options as any),
            mutationFn: (variables: unknown) => restRequest(namespace, procedureKey, variables),
          } as any);
        },
        mutateAsync: (variables: unknown) => restRequest(namespace, procedureKey, variables),
        fetch: (variables: unknown) => restRequest(namespace, procedureKey, variables),
        invalidate: async () => undefined,
        refetch: async () => undefined,
        cancel: async () => undefined,
        setData: () => undefined,
      };
    },
  });
}

export const apiClient: any = new Proxy({} as UnknownRecord, {
  get(_target, namespace: string) {
    if (namespace === "useUtils") {
      return () => ({
        matters: {
          list: { invalidate: async () => undefined },
          stats: { invalidate: async () => undefined },
          getTimeline: { invalidate: async () => undefined },
        },
        clients: { list: { invalidate: async () => undefined } },
      });
    }
    return procedureProxy(namespace);
  },
});

export type RouterInputs = Record<string, any>;
export type RouterOutputs = Record<string, any>;
