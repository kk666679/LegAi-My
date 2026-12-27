import type { ValidationIssue, ValidationResult, WorkflowEdge, WorkflowMeta, WorkflowNode } from "../types";

export function validateWorkflowGraph(input: { nodes: WorkflowNode[]; edges: WorkflowEdge[]; meta: WorkflowMeta }): ValidationResult {
  const issues: ValidationIssue[] = [];
  const { nodes, edges, meta } = input;
  const nodeIds = new Set(nodes.map((n) => n.id));

  if (!meta.name?.trim()) issues.push({ id: "meta-name", severity: "error", message: "Workflow name is required." });
  if (nodes.length === 0) issues.push({ id: "empty", severity: "error", message: "Workflow has no nodes." });

  const triggers = nodes.filter((n) => n.data.kind === "trigger");
  if (nodes.length > 0 && triggers.length === 0) issues.push({ id: "no-trigger", severity: "warning", message: "No trigger node found. Add a trigger to define how this workflow starts." });

  // disconnected nodes
  const connected = new Set<string>();
  for (const e of edges) { connected.add(e.source); connected.add(e.target); }
  for (const n of nodes) {
    if (nodes.length > 1 && !connected.has(n.id)) issues.push({ id: `disconnected-${n.id}`, severity: "warning", message: `“${n.data.title}” is not connected.`, nodeId: n.id });
  }

  // invalid edges
  for (const e of edges) {
    if (!nodeIds.has(e.source)) issues.push({ id: `edge-src-${e.id}`, severity: "error", message: `Edge ${e.id} references missing source node.`, edgeId: e.id });
    if (!nodeIds.has(e.target)) issues.push({ id: `edge-tgt-${e.id}`, severity: "error", message: `Edge ${e.id} references missing target node.`, edgeId: e.id });
    if (e.source === e.target) issues.push({ id: `edge-self-${e.id}`, severity: "error", message: `“${nodes.find(n=>n.id===e.source)?.data.title ?? e.source}” connects to itself.`, edgeId: e.id, nodeId: e.source });
  }

  // missing required fields
  for (const n of nodes) {
    for (const f of n.data.fields ?? []) {
      if (f.required) {
        const v = f.value;
        const empty = v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);
        if (empty) issues.push({ id: `req-${n.id}-${f.key}`, severity: "error", message: `“${n.data.title}”: ${f.label} is required.`, nodeId: n.id, field: f.key });
      }
    }
    // agent nodes should have prompt
    if (n.data.kind === "agent") {
      const hasPrompt = (n.data.fields ?? []).some((f: { key: string; value?: unknown }) => (f.key === "userPrompt" || f.key === "systemPrompt") && String(f.value ?? "").trim().length > 0) || String(n.data.userPrompt ?? "").trim() || String(n.data.systemPrompt ?? "").trim();
      if (!hasPrompt) issues.push({ id: `agent-prompt-${n.id}`, severity: "warning", message: `“${n.data.title}” has no prompt/instructions configured.`, nodeId: n.id });
    }
    // approval gates should have role
    if (n.data.subtype === "approval_gate" || n.data.kind === "approval") {
      const role = (n.data.fields ?? []).find((f: { key: string; value?: unknown }) => f.key === "approverRole")?.value;
      if (!role) issues.push({ id: `approval-role-${n.id}`, severity: "warning", message: `“${n.data.title}” has no approver role selected.`, nodeId: n.id });
    }
  }

  // unreachable nodes (from triggers)
  if (triggers.length > 0) {
    const adj = new Map<string, string[]>();
    for (const n of nodes) adj.set(n.id, []);
    for (const e of edges) adj.get(e.source)?.push(e.target);
    const seen = new Set<string>();
    const q = triggers.map((t) => t.id);
    while (q.length) { const id = q.shift()!; if (seen.has(id)) continue; seen.add(id); for (const nx of adj.get(id) ?? []) q.push(nx); }
    for (const n of nodes) {
      if (!seen.has(n.id) && n.data.kind !== "trigger") issues.push({ id: `unreachable-${n.id}`, severity: "warning", message: `“${n.data.title}” is unreachable from any trigger.`, nodeId: n.id });
    }
  }

  // cycle detection (simple DFS)
  const adj = new Map<string, string[]>();
  for (const n of nodes) adj.set(n.id, []);
  for (const e of edges) adj.get(e.source)?.push(e.target);
  const color = new Map<string, 0 | 1 | 2>();
  for (const n of nodes) color.set(n.id, 0);
  let hasCycle = false;
  const dfs = (id: string) => {
    if (hasCycle) return;
    color.set(id, 1);
    for (const nx of adj.get(id) ?? []) { const c = color.get(nx) ?? 0; if (c === 1) { hasCycle = true; return; } if (c === 0) dfs(nx); }
    color.set(id, 2);
  };
  for (const n of nodes) if ((color.get(n.id) ?? 0) === 0) dfs(n.id);
  if (hasCycle) issues.push({ id: "cycle", severity: "warning", message: "Workflow contains a cycle. Ensure loops are intentional and have exit conditions." });

  // dead-end outputs (non-output nodes with no outgoing)
  const outMap = new Map<string, number>();
  for (const n of nodes) outMap.set(n.id, 0);
  for (const e of edges) outMap.set(e.source, (outMap.get(e.source) ?? 0) + 1);
  for (const n of nodes) {
    const outs = n.data.outputs as Array<{ id: string }> | undefined;
    const expectsOut = !outs || outs.length > 0; // explicit empty outputs means terminal
    if (expectsOut && (outMap.get(n.id) ?? 0) === 0 && n.data.kind !== "output" && n.data.subtype !== "stop" && nodes.length > 1) {
      issues.push({ id: `deadend-${n.id}`, severity: "info", message: `“${n.data.title}” has no outgoing connection.`, nodeId: n.id });
    }
  }

  const ok = !issues.some((i) => i.severity === "error");
  return { ok, issues, checkedAt: new Date().toISOString() };
}
