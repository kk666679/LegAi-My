"use client";

import * as React from "react";
import { useDebate } from "@/hooks/useDebate";
import { DebateWorkspace } from "@/components/debate";
import { PageHeader } from "@/components/shared";

export default function DebatePage() {
  const { debate } = useDebate();
  return (
    <div className="space-y-4">
      <PageHeader title="Legal Debate & Analysis" description="Structured adversarial legal reasoning with evidence and verdicts." />
      <DebateWorkspace debate={debate} />
    </div>
  );
}
