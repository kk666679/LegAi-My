import type { WorkflowEdge, WorkflowGraph, WorkflowMeta, WorkflowNode } from "../types";
const KEY = "lawmate.workflows.v1";
type Store = Record<string, WorkflowGraph>;
function readStore(): Store { if (typeof window === "undefined") return {}; try { return JSON.parse(localStorage.getItem(KEY) || "{}") as Store; } catch { return {}; } }
function writeStore(store: Store) { if (typeof window === "undefined") return; localStorage.setItem(KEY, JSON.stringify(store)); }
export function saveWorkflowLocal(meta: WorkflowMeta, nodes: WorkflowNode[], edges: WorkflowEdge[]) {
  const store = readStore();
  store[meta.id] = { meta: { ...meta, updatedAt: new Date().toISOString() }, nodes, edges, version: (store[meta.id]?.version ?? 0) + 1 };
  writeStore(store); return store[meta.id];
}
export function loadWorkflowLocal(id: string): WorkflowGraph | null { return readStore()[id] ?? null; }
export function listWorkflowsLocal(): WorkflowGraph[] { return Object.values(readStore()).sort((a, b) => (b.meta.updatedAt || "").localeCompare(a.meta.updatedAt || "")); }
export function deleteWorkflowLocal(id: string) { const s = readStore(); delete s[id]; writeStore(s); }
