"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Loader2, Copy, Check, Sparkles } from "lucide-react";

interface AIStreamProps {
  children: React.ReactNode;
  loading?: boolean;
  className?: string;
  showControls?: boolean;
  onCopy?: (text: string) => void;
}

export function AIStream({
  children,
  loading = false,
  className,
  showControls = false,
  onCopy,
}: AIStreamProps) {
  const [copied, setCopied] = React.useState(false);

  const handleCopy = () => {
    const text = typeof children === "string" ? children : String(children);
    onCopy?.(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div
      className={cn(
        "relative flex flex-col gap-3 rounded-xl border border-border bg-card p-4",
        className
      )}
    >
      {loading && (
        <div className="absolute top-3 right-3 flex size-6 items-center justify-center rounded-full bg-muted text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
        </div>
      )}

      <div className="prose prose-sm max-w-none text-foreground/90">
        {children}
      </div>

      {showControls && (
        <div className="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={handleCopy}
            className="flex size-8 items-center justify-center rounded-lg bg-muted hover:bg-accent transition-colors"
            aria-label={copied ? "Copied!" : "Copy text"}
          >
            {copied ? (
              <Check className="size-4 text-green-500" />
            ) : (
              <Copy className="size-4" />
            )}
          </button>
          <span className="flex size-8 items-center justify-center rounded-full bg-accent/10 text-accent">
            <Sparkles className="size-4" />
          </span>
        </div>
      )}
    </div>
  );
}

// Hook for managing stream state if not using external hook
export function useAIStream(initialValue = "") {
  const [value, setValue] = React.useState(initialValue);
  const [isStreaming, setIsStreaming] = React.useState(false);

  const append = React.useCallback((chunk: string) => {
    setValue((prev) => prev + chunk);
  }, []);

  const reset = React.useCallback(() => {
    setValue(initialValue);
    setIsStreaming(false);
  }, [initialValue]);

  const start = React.useCallback(() => {
    setIsStreaming(true);
    setValue(initialValue);
  }, [initialValue]);

  const finish = React.useCallback(() => {
    setIsStreaming(false);
  }, []);

  return {
    value,
    isStreaming,
    append,
    reset,
    start,
    finish,
    setValue,
  };
}