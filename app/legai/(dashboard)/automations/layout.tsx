import * as React from "react";
import { DashboardShell } from "@/components/lawmate/DashboardShell";
import { AutomationsSidebar } from "./_components/sidebar";

export default function AutomationsLayout({ children }: { children: React.ReactNode }) {
  return (
    <DashboardShell showBreadcrumbs={false} fullBleed>
      <div className="flex min-h-[calc(100dvh-7rem)]">
        <aside className="hidden w-64 shrink-0 border-r border-border/60 md:block">
          <AutomationsSidebar />
        </aside>
        <main className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">{children}</main>
      </div>
    </DashboardShell>
  );
}
