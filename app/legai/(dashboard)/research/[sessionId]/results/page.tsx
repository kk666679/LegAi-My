// app/legai/research/[sessionId]/results/page.tsx
import { ResearchResultsPage } from "../../_components/research-results";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchResultsPage id={sessionId} />;
}
