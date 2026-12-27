import type { ReactNode } from "react";
import { DashboardSectionLayout } from "@/components/dashboard";

export default function DocumentsLayout({ children }: { children: ReactNode }) {
  return <DashboardSectionLayout>{children}</DashboardSectionLayout>;
}
