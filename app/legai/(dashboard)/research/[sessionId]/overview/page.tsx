import { ResearchSessionOverview } from "../../_components/research-session-overview";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchSessionOverview id={sessionId} />;
}
