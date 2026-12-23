import { ResearchCitationsPage } from "../../_components/research-citations";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ResearchCitationsPage id={sessionId} />;
}
