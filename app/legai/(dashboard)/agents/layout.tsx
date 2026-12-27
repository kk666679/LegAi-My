import type { ReactNode } from "react";
import { DashboardSectionLayout } from "@/components/dashboard";

export const metadata = {
  title: "AI Agents — LawMate",
  description: "Monitor, run, and govern AI agents across the workspace.",
};

export default function AgentsLayout({ children }: { children: ReactNode }) {
  return <DashboardSectionLayout>{children}</DashboardSectionLayout>;
}
