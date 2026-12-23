"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/PageHeader";
import { DebateSetup, DebatePreview } from "@/components/debate";
import { apiClient } from "@/clients";
import { DebateNavigation } from "../_components/debate-navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function NewDebatePage() {
  const router = useRouter();
  const startDebate = apiClient.debate.start.useMutation();
  const [tab, setTab] = React.useState<"setup" | "preview">("setup");

  const handleStart = async (input: {
    problem: string;
    citations: string[];
    rounds: number;
  }) => {
    const result = await startDebate.mutateAsync(input);
    const jobId = (result as { jobId?: string; id?: string })?.jobId ?? (result as { id?: string })?.id;
    if (jobId) router.push(`/legai/debate/${jobId}`);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Start a debate"
        description="Submit a legal question for multi-agent adversarial analysis, or preview the debate workspace."
      />
      <DebateNavigation />

      <Tabs value={tab} onValueChange={(v) => setTab(v as "setup" | "preview")}>
        <TabsList>
          <TabsTrigger value="setup">Set up debate</TabsTrigger>
          <TabsTrigger value="preview">Workspace preview</TabsTrigger>
        </TabsList>
        <TabsContent value="setup" className="mt-4">
          <DebateSetup
            onStart={handleStart}
            submitting={startDebate.isPending}
            error={startDebate.error?.message}
          />
        </TabsContent>
        <TabsContent value="preview" className="mt-4">
          <DebatePreview />
        </TabsContent>
      </Tabs>
    </div>
  );
}
