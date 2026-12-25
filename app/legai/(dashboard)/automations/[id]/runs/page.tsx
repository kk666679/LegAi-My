// app/automations/[id]/runs/page.tsx
import { WorkflowRunsPage } from "./runs-client";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <WorkflowRunsPage id={id} />;
}
