import type { WorkflowEdge, WorkflowMeta, WorkflowNode, WorkflowNodeStatus } from "../types";

export interface ExecutionCallbacks {
  onNodeStatus: (id: string, status: WorkflowNodeStatus, message?: string) => void;
  onLog: (message: string, kind?: "info" | "action" | "success" | "warning" | "error", nodeId?: string) => void;
}

export interface ExecuteInput {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  meta: WorkflowMeta;
  input?: Record<string, unknown>;
  onNodeStatus: ExecutionCallbacks["onNodeStatus"];
  onLog: ExecutionCallbacks["onLog"];
}

function sleep(ms: number) { return new Promise((r) => setTimeout(r, ms)); }

function getField(node: WorkflowNode, key: string): unknown {
  return node.data.fields?.find((f) => f.key === key)?.value ?? (node.data as any)[key];
}

function evaluateCondition(expr: string, ctx: Record<string, unknown>): boolean {
  const e = expr.trim();
  if (!e) return true;
  // safe minimal evaluator: supports {{var}} ==/!=/>/>=/</<= 'value', true/false, contains
  const interp = e.replace(/\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}/g, (_, k) => {
    const v = ctx[k] ?? ctx[k.split(".")[0]];
    return typeof v === "string" ? v : JSON.stringify(v ?? "");
  });
  const m = interp.match(/^\s*(.*?)\s*(==|!=|>=|<=|>|<|contains)\s*(.*?)\s*$/);
  if (m) {
    const left = m[1].trim().replace(/^['"]|['"]$/g, "");
    const op = m[2];
    const right = m[3].trim().replace(/^['"]|['"]$/g, "");
    if (op === "==") return left === right;
    if (op === "!=") return left !== right;
    if (op === "contains") return left.toLowerCase().includes(right.toLowerCase());
    const ln = Number(left), rn = Number(right);
    if (!Number.isNaN(ln) && !Number.isNaN(rn)) {
      if (op === ">") return ln > rn; if (op === "<") return ln < rn; if (op === ">=") return ln >= rn; if (op === "<=") return ln <= rn;
    }
  }
  if (interp.toLowerCase() === "true") return true;
  if (interp.toLowerCase() === "false") return false;
  return Boolean(interp);
}

async function runNode(node: WorkflowNode, ctx: Record<string, unknown>): Promise<{ output: unknown; nextHandle?: string; pause?: boolean }> {
  const kind = node.data.kind;
  const sub = node.data.subtype ?? "";
  // Simulated/safe local execution. Sensitive operations are marked and should be routed to backend in production.
  const baseDelay = 250 + Math.min(1200, (node.data.fields?.length ?? 0) * 80);
  await sleep(baseDelay);

  if (kind === "trigger") return { output: { triggeredAt: new Date().toISOString(), trigger: sub || "manual", input: ctx.input ?? null } };

  if (kind === "logic") {
    if (sub === "if_else") {
      const cond = String(getField(node, "condition") ?? "true");
      const ok = evaluateCondition(cond, ctx);
      return { output: { condition: cond, result: ok }, nextHandle: ok ? "true" : "false" };
    }
    if (sub === "approval_gate") {
      // Pause for human approval in real system; here we mark waiting then auto-approve in test mode.
      return { output: { status: "approved", approverRole: getField(node, "approverRole") ?? "lawyer", note: "Auto-approved in test run (configure HITL in production)." }, nextHandle: "approved" };
    }
    if (sub === "delay") { const ms = Math.min(2000, Number(getField(node, "durationMs") ?? 500)); await sleep(ms); return { output: { delayedMs: ms } }; }
    if (sub === "stop") return { output: { stopped: true } };
    if (sub === "error_handler") return { output: { handled: true }, nextHandle: "success" };
    return { output: { ok: true, subtype: sub } };
  }

  if (kind === "approval" || sub === "approval") {
    return { output: { status: "approved", note: "Auto-approved in test run" }, nextHandle: "approved" };
  }

  if (kind === "agent") {
    const prompt = String(getField(node, "userPrompt") ?? node.data.userPrompt ?? "");
    const model = String(getField(node, "model") ?? node.data.model ?? "ollama/llama3.1");
    // Safe local stub: do NOT fabricate legal citations. Return structured placeholder indicating backend execution needed.
    return {
      output: {
        status: "draft",
        model,
        promptPreview: prompt.slice(0, 160),
        message: "Agent execution stub: connect to backend /api/automations/run-node for real LLM execution. No legal authorities fabricated.",
        requiresHumanReview: Boolean(getField(node, "requiresHumanReview") ?? true),
      },
    };
  }

  if (kind === "research") {
    return { output: { status: "needs_backend", message: "Legal research must run via backend retrieval service for citation-traceable results.", query: getField(node, "query") ?? null, jurisdiction: getField(node, "jurisdiction") ?? "MY" } };
  }

  if (kind === "document") {
    return { output: { status: "ok", message: `Document step '${sub}' prepared. Connect backend processor for real file operations.`, subtype: sub } };
  }

  if (kind === "integration") {
    return { output: { status: "skipped", message: "Integration calls run on backend only. Configure integration and execute via server.", subtype: sub } };
  }

  if (kind === "output") {
    return { output: { status: "completed", subtype: sub, savedAt: new Date().toISOString() } };
  }

  if (kind === "transform" || kind === "input") {
    return { output: { status: "ok", value: getField(node, "value") ?? getField(node, "expression") ?? null, subtype: sub } };
  }

  return { output: { status: "ok", kind, subtype: sub } };
}

export async function executeWorkflow(input: ExecuteInput): Promise<void> {
  const { nodes, edges, onNodeStatus, onLog } = input;
  if (nodes.length === 0) { onLog("No nodes to execute.", "warning"); return; }
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const outgoing = new Map<string, WorkflowEdge[]>();
  for (const n of nodes) outgoing.set(n.id, []);
  for (const e of edges) outgoing.get(e.source)?.push(e);

  // reset statuses
  for (const n of nodes) onNodeStatus(n.id, "idle");

  const triggers = nodes.filter((n) => n.data.kind === "trigger");
  const startNodes = triggers.length ? triggers : [nodes[0]];
  const ctx: Record<string, unknown> = { input: input.input ?? {}, meta: { id: input.meta.id, name: input.meta.name } };
  const visitedCounts = new Map<string, number>();
  const queue: string[] = startNodes.map((n) => n.id);
  const maxSteps = Math.max(50, nodes.length * 5);
  let steps = 0;

  onLog(`Starting workflow “${input.meta.name}” (${nodes.length} nodes)`, "info");

  while (queue.length) {
    const id = queue.shift()!;
    const node = byId.get(id);
    if (!node) continue;
    const count = (visitedCounts.get(id) ?? 0) + 1;
    visitedCounts.set(id, count);
    if (count > 3) { onLog(`Skipped “${node.data.title}” (loop guard)`, "warning", id); onNodeStatus(id, "skipped", "Loop guard"); continue; }
    if (++steps > maxSteps) { onLog("Execution stopped: max step limit reached.", "error"); break; }

    onNodeStatus(id, "running");
    onLog(`Running “${node.data.title}”`, "action", id);
    try {
      const result = await runNode(node, ctx);
      ctx[id] = result.output;
      ctx.last = result.output;
      onNodeStatus(id, "success");
      onLog(`Completed “${node.data.title}”`, "success", id);

      const outs = outgoing.get(id) ?? [];
      let nextEdges = outs;
      if (result.nextHandle) {
        const matched = outs.filter((e) => (e.sourceHandle ?? "out") === result.nextHandle);
        nextEdges = matched.length ? matched : outs;
      }
      for (const e of nextEdges) {
        if (byId.has(e.target)) queue.push(e.target);
      }
      if (node.data.subtype === "stop") { onLog("Workflow stopped by Stop node.", "info", id); break; }
    } catch (err: any) {
      onNodeStatus(id, "failed", err?.message ?? "Unknown error");
      onLog(`Failed “${node.data.title}”: ${err?.message ?? "Unknown error"}`, "error", id);
      // route to error/failure edges if present
      const failEdges = (outgoing.get(id) ?? []).filter((e) => e.sourceHandle === "failure" || e.sourceHandle === "false");
      if (failEdges.length) { for (const e of failEdges) queue.push(e.target); }
      else break;
    }
  }

  onLog("Execution finished.", "info");
}
