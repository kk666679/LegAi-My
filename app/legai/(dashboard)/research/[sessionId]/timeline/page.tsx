import { ResearchTimelinePage } from "../../_components/research-timeline";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchTimelinePage id={sessionId} />;
}
