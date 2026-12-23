import { redirect } from "next/navigation";
export default function Page({ params }: { params: { sessionId: string } }) {
  redirect(`/legai/research/${params.sessionId}/results`);
}
