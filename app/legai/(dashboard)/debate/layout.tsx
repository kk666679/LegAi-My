import * as React from "react";
import { DashboardShell } from "@/components/lawmate/DashboardShell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <DashboardShell>{children}</DashboardShell>;
}
