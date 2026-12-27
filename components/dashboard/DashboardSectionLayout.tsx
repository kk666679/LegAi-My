import type { ReactNode } from "react";

/**
 * Full-height content wrapper for section routes.
 *
 * The canonical dashboard shell in the root `(dashboard)` layout provides the
 * global sidebar, top bar, breadcrumbs, and page container. This wrapper only
 * preserves a flex/height context for full-height section pages such as the
 * automation builder and drafting studio.
 */
export function DashboardSectionLayout({ children }: { children: ReactNode }) {
  return <div className="flex min-h-0 flex-1 flex-col">{children}</div>;
}