// app/automations/[id]/versions/page.tsx
import { WorkflowVersionsPage } from "./versions-client";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <WorkflowVersionsPage id={id} />;
}
