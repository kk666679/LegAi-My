import { redirect } from "next/navigation";
export default function Page() {
  redirect("/legai/contracts?withinDays=90");
}