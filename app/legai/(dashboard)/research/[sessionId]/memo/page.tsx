import { ResearchMemoPage } from "../../_components/research-memo";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchMemoPage id={sessionId} />;
}
