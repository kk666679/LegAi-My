import { redirect } from "next/navigation";
export default function Page() {
  redirect("/legai/documents?docType=CONTRACT");
}