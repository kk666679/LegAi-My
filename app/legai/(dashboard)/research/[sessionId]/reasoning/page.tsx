import { ResearchReasoningPage } from "../../_components/research-reasoning";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchReasoningPage id={sessionId} />;
}
