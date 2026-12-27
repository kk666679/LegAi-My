"use client";

import { ReactNode, useState } from "react";
import { TooltipProvider } from "@/components/ui/tooltip";
import {
  MobileSidebarDrawer,
  SidebarWithCollapse,
} from "@/components/dashboard/DashboardSidebar";
import { TopBar } from "@/components/lawmate/TopBar";
import { MobileBottomNav } from "@/components/lawmate/MobileBottomNav";
import { AppBreadcrumbs } from "@/components/shared/Breadcrumbs";
import { cn } from "@/lib/utils";

/**
 * DashboardShell — canonical application shell for /legai (dashboard) routes.
 *
 * Variants:
 * - "workspace" (default): sidebar + top bar + breadcrumbs + mobile nav. Use for
 *   standard dashboard pages.
 * - "focus": no sidebar/mobile nav; keeps top bar + constrained content width.
 *   Use for focused flows (editor/review) that still need app chrome.
 * - "bare": content only (no chrome). Use when a layout already provides chrome.
 *
 * Canonical shell for the LegAI workspace. Use this instead of per-page
 * sidebar/topbar composition.
 */
export type DashboardShellVariant = "workspace" | "focus" | "bare";

export interface DashboardShellProps {
  children: ReactNode;
  showBreadcrumbs?: boolean;
  fullBleed?: boolean;
  /** Selects the shell chrome. Defaults to "workspace". */
  variant?: DashboardShellVariant;
  /** Extra class for the content container. */
  className?: string;
}

export function DashboardShell({
  children,
  showBreadcrumbs = true,
  fullBleed = false,
  variant = "workspace",
  className,
}: DashboardShellProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  if (variant === "bare") {
    return <div className={cn("min-w-0", className)}>{children}</div>;
  }

  if (variant === "focus") {
    return (
      <TooltipProvider delayDuration={150}>
        <div className="flex min-h-screen flex-col bg-background">
          <TopBar />
          {showBreadcrumbs && (
            <div className="border-b bg-card/20 px-3 py-1.5 sm:px-4">
              <AppBreadcrumbs />
            </div>
          )}
          <main className="min-w-0 flex-1 overflow-x-hidden bg-muted/[0.18]">
            <div
              className={cn(
                fullBleed
                  ? "min-w-0"
                  : "mx-auto w-full max-w-[1680px] px-4 py-5 sm:px-6 sm:py-6 lg:px-8 lg:py-8",
                className,
              )}
            >
              {children}
            </div>
          </main>
        </div>
      </TooltipProvider>
    );
  }

  return (
    <TooltipProvider delayDuration={150}>
      <div className="flex min-h-dvh bg-background">
        <SidebarWithCollapse />
        <MobileSidebarDrawer open={mobileOpen} onOpenChange={setMobileOpen} />

        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar onMenu={() => setMobileOpen(true)} />
          {showBreadcrumbs && (
            <div className="border-b bg-card/20 px-3 py-1.5 sm:px-4">
              <AppBreadcrumbs />
            </div>
          )}
          <main className="min-w-0 flex-1 overflow-x-hidden bg-muted/[0.18] pb-20 md:pb-0">
            <div
              className={cn(
                fullBleed
                  ? "min-w-0"
                  : "mx-auto w-full max-w-[1680px] px-4 py-5 sm:px-6 sm:py-6 lg:px-8 lg:py-8",
                className,
              )}
            >
              {children}
            </div>
          </main>
          <MobileBottomNav />
        </div>
      </div>
    </TooltipProvider>
  );
}
