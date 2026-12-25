import { AuthorityDetailPage } from "../../../_components/authority-detail";

export default async function Page({ params }: { params: Promise<{ sessionId: string; authorityId: string }> }) {
  const { sessionId, authorityId } = await params;
  return <AuthorityDetailPage sessionId={sessionId} authorityId={authorityId} />;
}
