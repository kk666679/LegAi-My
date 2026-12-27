import type { ReactNode } from "react";
import { DashboardSectionLayout } from "@/components/dashboard";

export const metadata = {
  title: "Research — LawMate",
  description: "AI-powered legal research across Malaysian statutes, cases, and practice directions.",
};

export default function ResearchLayout({ children }: { children: ReactNode }) {
  return <DashboardSectionLayout>{children}</DashboardSectionLayout>;
}
