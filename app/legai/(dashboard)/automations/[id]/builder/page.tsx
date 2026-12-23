// app/automations/[id]/builder/page.tsx
import { BuilderPage } from "./builder-client";

export default async function Page({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ template?: string }> }) {
  const { id } = await params;
  const { template } = await searchParams;
  return <BuilderPage id={id} templateId={template} />;
}
