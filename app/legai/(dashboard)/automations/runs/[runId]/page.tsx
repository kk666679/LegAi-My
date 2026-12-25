// app/automations/runs/[runId]/page.tsx
import { RunDetailPage } from "./run-client";

export default async function Page({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = await params;
  return <RunDetailPage runId={runId} />;
}
