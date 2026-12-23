import { redirect } from "next/navigation";
export default function Page({ params }: { params: { id: string } }) {
  redirect(`/legai/matters/${params.id}?tab=overview`);
}