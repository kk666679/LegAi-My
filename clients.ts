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
  unsupported?: string;
}

function resolveFastApiEndpoint(
  namespace: string,
  procedure: string,
  input?: unknown,
): FastApiEndpoint {
  const record =
    input && typeof input === "object" && !Array.isArray(input)
      ? (input as UnknownRecord)
      : {};
  const asString = (value: unknown) =>
    typeof value === "string" ? value : undefined;
  const stringId = asString(input);
  const matterId =
    asString(record.matterId) ??
    asString(record.matter_id) ??
    asString(record.id);
  const docId =
    asString(record.documentId) ??
    asString(record.docId) ??
    asString(record.doc_id) ??
    (typeof input === "string" ? input : undefined);
  const runId = asString(record.runId) ?? asString(record.run_id) ?? stringId;

  if (namespace === "auth") {
    if (procedure === "login" || procedure === "signup" || procedure === "register") {
      return { path: "/v1/auth/login", method: "POST" };
    }
    if (procedure === "me" || procedure === "listUsers") {
      return { path: "/v1/auth/me", method: "GET" };
    }
    if (procedure === "logout") {
      return { path: "", method: "POST", unsupported: "logout is handled locally; FastAPI exposes no logout endpoint" };
    }
  }

  if (namespace === "matters") {
    if (procedure === "list") return { path: "/v1/matters", method: "GET" };
    if (procedure === "create") return { path: "/v1/matters", method: "POST" };
    if (procedure === "getById" && matterId) {
      return { path: `/v1/matters/${matterId}`, method: "GET", unsupported: "FastAPI has no get-matter-by-id endpoint" };
    }
  }

  if (namespace === "documents" && matterId) {
    if (procedure === "list") {
      return { path: `/v1/matters/${matterId}/documents`, method: "GET" };
    }
    if (procedure === "getById" && docId) {
      return { path: `/v1/matters/${matterId}/documents/${docId}`, method: "GET" };
    }
    if (procedure === "create") {
      return { path: `/v1/matters/${matterId}/documents`, method: "POST" };
    }
    if (procedure === "delete" && docId) {
      return { path: `/v1/matters/${matterId}/documents/${docId}`, method: "DELETE" };
    }
  }

  if (namespace === "hitl" && matterId) {
    if (procedure === "listAll" || procedure === "listPending") {
      return { path: `/v1/matters/${matterId}/approvals`, method: "GET" };
    }
    const approvalId =
      asString(record.approvalId) ??
      asString(record.id) ??
      stringId;
    if (procedure === "approve" && approvalId) {
      return { path: `/v1/approvals/${approvalId}/approve`, method: "POST" };
    }
    if (procedure === "reject" && approvalId) {
      return { path: `/v1/approvals/${approvalId}/reject`, method: "POST" };
    }
  }

  if (namespace === "agents" && matterId) {
    if (procedure === "retrieve") {
      return { path: `/v1/matters/${matterId}/search`, method: "POST" };
    }
    if (procedure === "retrieve" || procedure === "orchestrate") {
      return { path: `/v1/matters/${matterId}/search`, method: "POST" };
    }
  }

  if (namespace === "agents" && procedure === "debateStatus" && runId) {
    return { path: `/v1/agent-runs/${runId}`, method: "GET" };
  }

  return {
    path: "",
    method: "GET",
    unsupported: `No FastAPI endpoint is implemented for ${namespace}.${procedure}`,
  };
}

async function restRequest(
  namespace: string,
  procedure: string,
  input?: unknown,
  method?: "GET" | "POST" | "PATCH" | "DELETE",
): Promise<unknown> {
  const normalizedInput =
    input && typeof input === "object" && !Array.isArray(input)
      ? (input as UnknownRecord)
      : undefined;

  const resolver = resolveFastApiEndpoint(namespace, procedure, input);
  if (resolver.unsupported) {
    throw new Error(resolver.unsupported);
  }
  let path = `/api/v1${resolver.path.replace(/^\/v1/, "")}`;
  let requestMethod = method ?? resolver.method;

  let body: string | undefined;
  if (requestMethod === "GET") {
    const search = new URLSearchParams();
    if (normalizedInput) {
      for (const [key, value] of Object.entries(normalizedInput)) {
        if (value !== undefined && value !== null) {
          search.set(key, String(value));
        }
      }
    }
    const query = search.toString();
    if (query) path += `?${query}`;
  } else if (input !== undefined) {
    body = JSON.stringify(normalizedInput ?? input);
  }

  const token = getToken();
  const response = await fetch(path, {
    method: requestMethod,
    headers: {
      "content-type": "application/json",
      ...(token ? { authorization: `Bearer ${token}` } : {}),
    },
    body,
  });

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    const message =
      typeof data === "object" && data !== null && "message" in data
        ? String((data as UnknownRecord).message)
        : `REST request failed (${response.status})`;
    throw new Error(message);
  }

  return data;
}

function procedureProxy(namespace: string): UnknownRecord {
  return new Proxy({}, {
    get(_target, procedureKey: string) {
      if (typeof procedureKey !== "string") return undefined;

      return {
        useQuery(input?: unknown, options?: UseQueryOptions<unknown>) {
          return useQuery({
            ...options,
            queryKey: [namespace, procedureKey, input],
            queryFn: () => restRequest(namespace, procedureKey, input),
          });
        },
        useInfiniteQuery(
          input?: unknown,
          options?: Record<string, unknown>,
        ) {
          return useInfiniteQuery({
            ...(options as Record<string, unknown>),
            queryKey: [namespace, procedureKey, input],
            queryFn: ({ pageParam }: { pageParam?: unknown }) =>
              restRequest(namespace, procedureKey, {
                ...(typeof input === "object" && input !== null ? input as UnknownRecord : {}),
                cursor: pageParam,
              }),
            getNextPageParam: (lastPage: unknown) =>
              typeof lastPage === "object" && lastPage !== null &&
              "nextCursor" in lastPage
                ? (lastPage as UnknownRecord).nextCursor
                : undefined,
            initialPageParam: undefined,
          } as never);
        },
        useMutation(options?: UseMutationOptions<unknown, Error, unknown>) {
          return useMutation({
            ...options,
            mutationFn: (variables: unknown) =>
              restRequest(namespace, procedureKey, variables),
          });
        },
      };
    },
  });
}

// The REST procedure surface is intentionally dynamic; procedures are resolved
// at runtime by namespace and forwarded through the catch-all REST relay.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const apiClient: any = new Proxy({} as UnknownRecord, {
  get(_target, namespace: string) {
    return procedureProxy(namespace);
  },
});

export type RouterInputs = Record<string, never>;
export type RouterOutputs = any;
