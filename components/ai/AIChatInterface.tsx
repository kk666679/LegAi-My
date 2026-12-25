"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Send, Loader2, Sparkles } from "lucide-react";
import { AIStatusBadge, type AIStatus } from "@/components/ai/AIStatusBadge";
import { AIConfidenceMeter } from "@/components/ai/AIConfidenceMeter";
import { AICitation, type LegalCitation } from "@/components/ai/AICitation";
import { AIOrb } from "@/components/ai/AIOrb";

interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations?: LegalCitation[];
  confidence?: number;
  status?: AIStatus;
  hitlLevel?: number;
  createdAt?: Date;
}

interface AIChatInterfaceProps {
  messages: Message[];
  onSend: (content: string) => void | Promise<void>;
  isStreaming?: boolean;
  placeholder?: string;
  disabled?: boolean;
  className?: string;
}

export function AIChatInterface({
  messages,
  onSend,
  isStreaming = false,
  placeholder = "Ask a legal question…",
  disabled = false,
  className,
}: AIChatInterfaceProps) {
  const inputRef = React.useRef<HTMLInputElement>(null);
  const [inputValue, setInputValue] = React.useState("");
  const scrollRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isStreaming]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || disabled || isStreaming) return;
    onSend(inputValue);
    setInputValue("");
  };

  return (
    <div className={cn("flex flex-col h-full w-full", className)}>
      <div className="flex items-center justify-between gap-4 px-4 py-3 border-b border-border bg-background/50">
        <div className="flex items-center gap-3">
          <AIOrb variant="drift" size="sm" active={isStreaming} label="AI assistant" />
          <div>
            <h3 className="font-heading font-semibold text-sm text-foreground">Legal AI Assistant</h3>
            <p className="text-[10px] text-muted-foreground">
              Malaysian law context · {isStreaming ? "Streaming…" : "Ready"}
            </p>
          </div>
        </div>
        <AIStatusBadge
          status={isStreaming ? "streaming" : "ready"}
          size="sm"
          className="text-[10px] px-2 py-1"
        />
      </div>
      <div
        className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar"
        ref={scrollRef}
      >
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center opacity-60">
            <AIOrb variant="glow" size="lg" label="AI" />
            <p className="mt-4 text-sm text-muted-foreground">
              Start by asking a legal question. I can help with case analysis,
              document drafting, and legal research.
            </p>
          </div>
        )}
        {messages.map((message) => (
          <div
            key={message.id}
            className={cn(
              "flex flex-col gap-2 animate-in fade-in slide-in-from-y-4 duration-300",
              message.role === "user" ? "items-end" : "items-start"
            )}
          >
            {message.role === "user" && (
              <div className="flex flex-col items-end gap-1">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-medium text-muted-foreground">
                    You
                  </span>
                  <AIOrb variant="compact" size="sm" label="You" />
                </div>
                <Card className="max-w-[80%] rounded-t-lg rounded-br-lg bg-primary text-primary-foreground p-3 shadow-sm">
                  <p className="text-sm leading-relaxed">{message.content}</p>
                </Card>
                <span className="text-[10px] text-muted-foreground">
                  {message.createdAt?.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                </span>
              </div>
            )}

            {message.role === "assistant" && (
              <div className="flex flex-col items-start gap-1">
                <div className="flex items-center gap-2">
                  <AIOrb
                    variant="default"
                    size="sm"
                    active={
                      isStreaming &&
                      message.id === messages[messages.length - 1]?.id
                    }
                    label="AI"
                  />
                  <span className="text-[10px] font-medium text-muted-foreground">
                    Legal AI
                  </span>
                </div>
                <Card className="max-w-[80%] rounded-t-lg rounded-bl-lg border border-border bg-card p-3 shadow-sm">
                  <div className="prose prose-sm max-w-none text-foreground/90 leading-relaxed">
                    {message.content}
                  </div>
                  {message.citations?.length && (
                    <div className="mt-3 pt-3 border-t border-border/50">
                      <AICitation citation={message.citations[0]} variant="badge" />
                      {message.citations.length > 1 && (
                        <span className="ml-2 text-[10px] text-muted-foreground/70">
                          +{message.citations.length - 1} more
                        </span>
                      )}
                    </div>
                  )}
                  {message.confidence != null && (
                    <div className="mt-2 flex items-center gap-2">
                      <AIConfidenceMeter score={message.confidence} size="sm" showLabel={false} />
                    </div>
                  )}
                </Card>
                <span className="text-[10px] text-muted-foreground">
                  {message.createdAt?.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                </span>
              </div>
            )}
          </div>
        ))}
        {isStreaming && (
          <div className="flex items-start gap-2">
            <AIOrb variant="drift" size="sm" active label="AI" />
            <Card className="rounded-t-lg rounded-bl-lg border border-border bg-card p-3 shadow-sm animate-pulse">
              <div className="flex gap-1.5">
                <span className="h-2 w-2 rounded-full bg-primary animate-pulse" />
                <span className="h-2 w-2 rounded-full bg-primary animate-pulse" style={{ animationDelay: "0.1s" }} />
                <span className="h-2 w-2 rounded-full bg-primary animate-pulse" style={{ animationDelay: "0.2s" }} />
              </div>
            </Card>
          </div>
        )}
      </div>

      <form onSubmit={handleSubmit} className="border-t border-border bg-background p-3">
        <div className="flex items-end gap-2">
          <Input
            ref={inputRef}
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder={placeholder}
            disabled={disabled || isStreaming}
            className="flex-1 text-sm"
          />
          <Button
            type="submit"
            disabled={!inputValue.trim() || disabled || isStreaming}
            className="bg-gradient-to-r from-[hsl(var(--brand-blue))] to-[hsl(var(--brand-indigo))] hover:from-[hsl(var(--brand-blue-dark))] hover:to-[hsl(var(--brand-indigo))]"
          >
            {isStreaming ? (
              <>
                <Loader2 className="size-4 animate-spin mr-2" />
                Streaming
              </>
            ) : (
              <>
                <Send className="size-4 mr-2" />
                Send
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
}