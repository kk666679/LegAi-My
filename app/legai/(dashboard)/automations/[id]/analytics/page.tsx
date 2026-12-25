// app/automations/[id]/analytics/page.tsx
import { WorkflowAnalyticsPage } from "./analytics-client";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <WorkflowAnalyticsPage id={id} />;
}
