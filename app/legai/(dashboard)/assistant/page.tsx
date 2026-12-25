"use client";

import * as React from "react";
import { AIChatInterface } from "@/components/ai/AIChatInterface";
import { PageHeader } from "@/components/shared";
interface Message { id: string; role: "user" | "assistant" | "system"; content: string; citations?: any[]; confidence?: number; status?: any; hitlLevel?: number; createdAt?: Date; }

export default function AssistantPage() {
  const [messages, setMessages] = React.useState<Message[]>([]);
  const [streaming, setStreaming] = React.useState(false);

  const handleSend = async (content: string) => {
    const userMsg: Message = { id: crypto.randomUUID(), role: "user", content, createdAt: new Date() };
    setMessages((m) => [...m, userMsg]);
    setStreaming(true);
    await new Promise((r) => setTimeout(r, 600));
    const reply: Message = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "This is a demo response. Connect this panel to a verified LLM endpoint for production answers. Always verify legal authorities before relying on AI output.",
      createdAt: new Date(),
      confidence: 0.6,
    };
    setMessages((m) => [...m, reply]);
    setStreaming(false);
  };

  return (
    <div className="flex h-[calc(100vh-10rem)] flex-col">
      <PageHeader title="AI Command Center" description="Context-aware legal AI assistant." />
      <div className="min-h-0 flex-1">
        <AIChatInterface messages={messages} onSend={handleSend} isStreaming={streaming} />
      </div>
    </div>
  );
}
