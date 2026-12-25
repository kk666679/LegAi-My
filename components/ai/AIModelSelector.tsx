"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Brain, Check, ShieldCheck, Layers, Zap } from "lucide-react";

export type DataClass = "public" | "internal" | "confidential" | "privileged";

export interface AIModel {
  id: string;
  name: string;
  provider: "ollama" | "openai" | "anthropic" | "deepinfra";
  dataClass: DataClass[];
  contextWindow: number;
  speed: "fast" | "medium" | "slow";
  local: boolean;
  description: string;
}

export const DEFAULT_MODELS: AIModel[] = [
  {
    id: "llama3.1",
    name: "Llama 3.1",
    provider: "ollama",
    dataClass: ["public", "internal", "confidential", "privileged"],
    contextWindow: 131072,
    speed: "fast",
    local: true,
    description: "Local model — suitable for all data classes including privileged.",
  },
  {
    id: "mxbai-embed",
    name: "mxbai-embed-large",
    provider: "ollama",
    dataClass: ["public", "internal", "confidential", "privileged"],
    contextWindow: 512,
    speed: "fast",
    local: true,
    description: "Embedding model for semantic search.",
  },
  {
    id: "gpt-4o",
    name: "GPT-4o",
    provider: "openai",
    dataClass: ["public", "internal"],
    contextWindow: 128000,
    speed: "medium",
    local: false,
    description: "Remote model — public and internal data only.",
  },
];

interface AIModelSelectorProps {
  value?: string;
  onValueChange?: (id: string) => void;
  allowedDataClass?: DataClass;
  disabled?: boolean;
  className?: string;
  showBadge?: boolean;
}

export function AIModelSelector({
  value,
  onValueChange,
  allowedDataClass,
  disabled = false,
  className,
  showBadge = true,
}: AIModelSelectorProps) {
  const models = allowedDataClass
    ? DEFAULT_MODELS.filter((m) => m.dataClass.includes(allowedDataClass))
    : DEFAULT_MODELS;

  const selected = models.find((m) => m.id === value) || models[0];

  return (
    <div className={cn("flex flex-col gap-2 w-full", className)}>
      <Select
        value={value ?? selected.id}
        onValueChange={onValueChange}
        disabled={disabled}
      >
        <SelectTrigger className="w-full">
          <SelectValue placeholder="Select AI model" />
        </SelectTrigger>
        <SelectContent>
          {models.map((model) => (
            <SelectItem
              key={model.id}
              value={model.id}
              className="flex items-center gap-3 py-2"
            >
              <div className="flex size-8 items-center justify-center rounded-lg bg-muted">
                <Brain className="size-4 text-muted-foreground" />
              </div>
              <div className="flex flex-col min-w-0">
                <span className="font-medium text-foreground truncate">
                  {model.name}
                </span>
                <span className="text-xs text-muted-foreground truncate">
                  {model.provider} · {model.contextWindow.toLocaleString()} ctx
                </span>
              </div>
              {model.local && (
                <span className="text-xs bg-green-500/10 text-green-600 dark:text-green-400 px-2 py-0.5 rounded-full">
                  Local
                </span>
              )}
              {showBadge && selected.id === model.id && (
                <span className="ml-auto flex size-3 items-center justify-center rounded-full bg-primary text-primary-foreground text-[10px]">
                  <Check className="size-2.5" />
                </span>
              )}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {selected && showBadge && (
        <div className="flex items-center gap-2 text-xs">
          <ShieldCheck className="size-3.5 text-muted-foreground" />
          <span className="text-muted-foreground/80">
            Data class: {allowedDataClass ?? "all"}{" "}
            {selected.dataClass.includes(allowedDataClass ?? "public") ? (
              <span className="text-green-600 dark:text-green-400 font-medium">✓ permitted</span>
            ) : (
              <span className="text-amber-600 dark:text-amber-400 font-medium">✗ restricted</span>
            )}
          </span>
        </div>
      )}
    </div>
  );
}