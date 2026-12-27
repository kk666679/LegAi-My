import type { Edge, Node } from "@xyflow/react";
import type { ReactNode } from "react";

export type NodeKind =
  | "trigger" | "input" | "agent" | "research" | "document" | "logic" | "transform" | "integration" | "output" | "approval"
  | "action" | "condition" | "delay" | "loop" | "human";

export type NodeAccent = "violet" | "blue" | "amber" | "green" | "cyan" | "pink" | "red" | "slate" | "orange" | "teal";

export type NodeIconKey =
  | "inbox" | "bot" | "branch" | "message" | "clock" | "file" | "filter" | "user" | "shield" | "zap" | "webhook" | "database"
  | "search" | "scale" | "book" | "globe" | "upload" | "download" | "play" | "pause" | "check" | "x" | "settings" | "code"
  | "transform" | "mail" | "calendar" | "bell" | "link" | "folder" | "scan" | "compare" | "template" | "export" | "alert" | "gavel" | "building" | "tag";

export type FieldType = "text" | "textarea" | "number" | "boolean" | "select" | "json" | "date" | "user" | "matter" | "document" | "model" | "prompt" | "multiselect" | "variable";

export interface NodeConfigField {
  key: string; label: string; type: FieldType; value?: unknown;
  options?: Array<{ label: string; value: string }>;
  placeholder?: string; required?: boolean; help?: string;
  group?: "general" | "config" | "execution" | "ai" | "advanced";
}

export type WorkflowNodeStatus = "idle" | "configured" | "ready" | "queued" | "running" | "success" | "completed" | "failed" | "paused" | "waiting_for_approval" | "skipped" | "waiting";

export interface NodePort { id: string; label?: string; type?: "default" | "true" | "false" | "success" | "failure" | "approved" | "rejected"; }
export interface NodeRuntime { startedAt?: string; finishedAt?: string; durationMs?: number; attempts?: number; input?: unknown; output?: unknown; logs?: string[]; }

export interface NodeData extends Record<string, unknown> {
  kind: NodeKind; subtype?: string; title: string; description?: string;
  icon?: NodeIconKey; accent?: NodeAccent; config?: string; fields?: NodeConfigField[];
  status?: WorkflowNodeStatus; errorMessage?: string; inputs?: NodePort[]; outputs?: NodePort[];
  runtime?: NodeRuntime;
  agentId?: string; model?: string; systemPrompt?: string; userPrompt?: string; temperature?: number;
  outputSchema?: string; timeoutMs?: number; retryCount?: number; requiresHumanReview?: boolean;
  inputMapping?: Record<string, string>; outputMapping?: Record<string, string>;
  permissions?: string[]; tags?: string[];
}

export type WorkflowNode = Node<NodeData>;
export type EdgeKind = "default" | "conditional" | "animated" | "success" | "failure";
export interface WorkflowEdgeData extends Record<string, unknown> { kind?: EdgeKind; conditionLabel?: string; }
export type WorkflowEdge = Edge<WorkflowEdgeData>;

export interface PaletteItem {
  kind: NodeKind; subtype?: string; title: string; description: string; accent: NodeAccent;
  icon?: NodeIconKey; category: string; keywords?: string[]; defaultFields?: NodeConfigField[];
  defaultOutputs?: NodePort[]; defaultInputs?: NodePort[];
}

export interface WorkflowTemplate { id: string; name: string; description: string; category: string; nodes: WorkflowNode[]; edges: WorkflowEdge[]; tags?: string[]; }
export interface WorkflowEvent { id: string; timestamp: string; kind: "info" | "action" | "success" | "warning" | "error"; message: string; nodeId?: string; userId?: string; }
export interface WorkflowRun {
  id: string; workflowId: string; startedAt: string; finishedAt?: string;
  status: "queued" | "running" | "success" | "failed" | "cancelled" | "paused" | "waiting_for_approval";
  trigger?: string; durationMs?: number;
  nodeResults?: Array<{ nodeId: string; status: WorkflowNodeStatus; message?: string; startedAt?: string; finishedAt?: string; durationMs?: number; input?: unknown; output?: unknown; }>;
  logs?: Array<{ ts: string; level: "info" | "warn" | "error"; message: string; nodeId?: string }>;
}
export interface WorkflowVersion { id: string; workflowId: string; versionNumber: number; createdAt: string; authorName?: string; summary?: string; isCurrent?: boolean; snapshot?: { nodes: WorkflowNode[]; edges: WorkflowEdge[]; meta?: Partial<WorkflowMeta> }; }
export interface WorkflowMeta { id: string; name: string; description?: string; category?: string; status: "draft" | "active" | "paused" | "archived" | "published"; ownerId?: string; ownerName?: string; matterId?: string; tags?: string[]; createdAt: string; updatedAt: string; publishedAt?: string; version?: number; }
export interface WorkflowStats { totalRuns: number; successRate: number; avgDurationMs: number; lastRunAt?: string; activeRuns: number; }
export interface WorkflowCapabilities { canEdit: boolean; canRun: boolean; canDelete: boolean; canShare: boolean; canPublish: boolean; }
export interface AutomationAIIntent { id: string; label: string; icon?: ReactNode; prompt: string; description?: string; }

export interface ValidationIssue { id: string; severity: "error" | "warning" | "info"; message: string; nodeId?: string; edgeId?: string; field?: string; }
export interface ValidationResult { ok: boolean; issues: ValidationIssue[]; checkedAt: string; }
export interface WorkflowGraph { meta: WorkflowMeta; nodes: WorkflowNode[]; edges: WorkflowEdge[]; version?: number; }

export type { Node, Edge, ReactNode };
