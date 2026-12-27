import type { ReactNode } from "react";
import { DashboardSectionLayout } from "@/components/dashboard";

export const metadata = {
  title: "Settings — LawMate",
  description: "Manage your workspace, account, and preferences.",
};

export default function SettingsLayout({ children }: { children: ReactNode }) {
  return <DashboardSectionLayout>{children}</DashboardSectionLayout>;
}
