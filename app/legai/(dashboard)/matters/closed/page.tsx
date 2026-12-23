import { redirect } from "next/navigation";
export default function Page() {
  redirect("/legai/matters?status=closed");
}