"use client";

import { Button } from "@/components/ui/button";
import { AIBadge } from "@/components/ai/aibadge";
import { AIStatusIndicator } from "@/components/ai/aistatus-indicator";
import { ArtifactCard } from "@/components/ai/legal/artifact-card";
import {
  ClassificationIndicator,
  type AIClassification,
  InsufficientEvidence,
} from "@/components/ai/legal";

function isAIClassification(value: string): value is AIClassification {
  return (
    value === "public" ||
    value === "internal" ||
    value === "confidential" ||
    value === "privileged"
  );
}

export interface StudioAIMessage {
  id: string;
  role: "assistant" | "user";
  content: string;
}

export interface StudioAIAction {
  id: string;
  label: string;
}

export function StudioAIPanel({
  messages,
  running,
  actions = [],
  onAction,
  composerSlot,
  classification = "confidential",
  onClassificationChange,
  documentTitle,
  documentBody,
}: {
  messages: StudioAIMessage[];
  running?: string | null;
  actions?: StudioAIAction[];
  onAction?: (id: string, label: string) => void;
  composerSlot?: React.ReactNode;
  classification?: AIClassification;
  onClassificationChange?: (classification: AIClassification) => void;
  documentTitle?: string;
  documentBody?: string;
}) {
  return (
    <section className="flex h-full flex-col gap-3">
      <header className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold">Drafting assistant</h2>
        <AIBadge variant="outline" size="sm">
          Policy context
        </AIBadge>
      </header>
      <div className="space-y-2 rounded-md border border-border/60 p-3">
        <AIStatusIndicator
          status={running ? "busy" : "offline"}
          label={running ?? "AI drafting is not connected"}
          showPulse={Boolean(running)}
          size="sm"
        />
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="studio-classification" className="text-xs font-medium">
            Document classification
          </label>
          <select
            id="studio-classification"
            value={classification}
            onChange={(event) => {
              const value = event.currentTarget.value;
              if (isAIClassification(value)) onClassificationChange?.(value);
            }}
            disabled={!onClassificationChange}
            className="h-8 rounded-md border border-border bg-background px-2 text-xs"
          >
            <option value="public">Public</option>
            <option value="internal">Internal</option>
            <option value="confidential">Confidential</option>
            <option value="privileged">Privileged</option>
          </select>
        </div>
        <ClassificationIndicator classification={classification} />
        <p className="text-[11px] leading-relaxed text-muted-foreground">
          Classification is session-only. This studio does not send your draft or classification to an AI
          service.
        </p>
      </div>
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
        {messages.length === 0 ? (
          <InsufficientEvidence
            suggestedActions={["Add verified source material before relying on legal claims."]}
          />
        ) : null}
        {messages.map((message) => (
          <div key={message.id} className="rounded-md bg-muted/50 p-3 text-sm">
            <p className="mb-1 text-xs font-medium capitalize text-muted-foreground">{message.role}</p>
            <p className="whitespace-pre-wrap">{message.content}</p>
          </div>
        ))}
        {documentBody?.trim() ? (
          <ArtifactCard
            title={documentTitle || "Current draft"}
            status="draft"
            content={documentBody}
          />
        ) : null}
      </div>
      <div className="flex flex-wrap gap-1">
        {actions.map((action) => (
          <Button
            key={action.id}
            size="sm"
            variant="outline"
            onClick={() => onAction?.(action.id, action.label)}
          >
            {action.label}
          </Button>
        ))}
      </div>
      {composerSlot}
    </section>
  );
}
