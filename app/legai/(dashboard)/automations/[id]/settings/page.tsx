// app/automations/[id]/settings/page.tsx
import { WorkflowSettingsPage } from "./settings-client";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <WorkflowSettingsPage id={id} />;
}
