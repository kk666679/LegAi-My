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
import {
  Message,
  MessageContent,
} from "@/components/ai-elements/message";
import { Reasoning, ReasoningTrigger, ReasoningContent } from "@/components/ai-elements/reasoning";
import { Sources, SourcesTrigger, SourcesContent, Source } from "@/components/ai-elements/sources";
import { Suggestions, Suggestion } from "@/components/ai-elements/suggestion";
import { Artifact, ArtifactHeader, ArtifactTitle, ArtifactContent } from "@/components/ai-elements/artifact";
import { InlineCitation } from "@/components/ai-elements/inline-citation";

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
  reasoning?: string;
  sources?: { title: string; href?: string }[];
  citations?: { label: string; excerpt?: string }[];
}

export interface StudioAIAction {
  id: string;
  label: string;
}

export interface StudioQualityScore {
  coverage: number;
  citationCount: number;
  wordCount: number;
  unsupportedAssertions: string[];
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
  quality,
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
  quality?: StudioQualityScore;
}) {
  const suggestions = [
    "Summarise payment terms",
    "Flag playbook deviations",
    "Draft counter-proposal for clause 3",
    "Verify all citations",
  ];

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

      {/* Quality scoring */}
      {quality ? (
        <Artifact>
          <ArtifactHeader>
            <ArtifactTitle>Quality score</ArtifactTitle>
          </ArtifactHeader>
          <ArtifactContent>
            <div className="grid grid-cols-3 gap-2 text-xs">
              <div className="rounded-md bg-muted/40 p-2 text-center">
                <div className="text-lg font-semibold tabular-nums">{Math.round(quality.coverage * 100)}%</div>
                <div className="text-muted-foreground">Coverage</div>
              </div>
              <div className="rounded-md bg-muted/40 p-2 text-center">
                <div className="text-lg font-semibold tabular-nums">{quality.citationCount}</div>
                <div className="text-muted-foreground">Citations</div>
              </div>
              <div className="rounded-md bg-muted/40 p-2 text-center">
                <div className="text-lg font-semibold tabular-nums">{quality.wordCount}</div>
                <div className="text-muted-foreground">Words</div>
              </div>
            </div>
            {quality.unsupportedAssertions.length > 0 ? (
              <ul className="mt-2 space-y-1 text-[11px] text-amber-600 dark:text-amber-400">
                {quality.unsupportedAssertions.map((a, i) => (
                  <li key={i}>• {a}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-[11px] text-emerald-600 dark:text-emerald-400">
                All assertions supported by citations.
              </p>
            )}
          </ArtifactContent>
        </Artifact>
      ) : null}

      {/* Suggestions */}
      <Suggestions>
        {suggestions.map((s) => (
          <Suggestion key={s} suggestion={s} onClick={() => onAction?.("suggest", s)} />
        ))}
      </Suggestions>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
        {messages.length === 0 ? (
          <InsufficientEvidence
            suggestedActions={["Add verified source material before relying on legal claims."]}
          />
        ) : null}
        {messages.map((message) => (
          <Message key={message.id} from={message.role === "user" ? "user" : "assistant"}>
            <MessageContent>
              {message.reasoning ? (
                <Reasoning defaultOpen={false}>
                  <ReasoningTrigger />
                  <ReasoningContent>{message.reasoning}</ReasoningContent>
                </Reasoning>
              ) : null}
              <p className="whitespace-pre-wrap">{message.content}</p>
              {message.citations && message.citations.length > 0 ? (
                <div className="mt-2 flex flex-wrap gap-1">
                  {message.citations.map((c, i) => (
                    <InlineCitation key={i}>
                      <span className="text-[10px] text-muted-foreground">[{c.label}]</span>
                    </InlineCitation>
                  ))}
                </div>
              ) : null}
              {message.sources && message.sources.length > 0 ? (
                <Sources>
                  <SourcesTrigger count={message.sources.length} />
                  <SourcesContent>
                    {message.sources.map((src, i) => (
                      <Source key={i} href={src.href} title={src.title} />
                    ))}
                  </SourcesContent>
                </Sources>
              ) : null}
            </MessageContent>
          </Message>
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
