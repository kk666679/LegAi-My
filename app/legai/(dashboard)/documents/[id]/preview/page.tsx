import { redirect } from "next/navigation";
export default function Page({ params }: { params: { id: string } }) {
  redirect(`/legai/documents/${params.id}?tab=preview`);
}