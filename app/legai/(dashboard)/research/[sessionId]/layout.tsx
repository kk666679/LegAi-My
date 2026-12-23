// app/legai/research/[sessionId]/layout.tsx
import * as React from "react";
import { SessionScopedNav } from "../_components/session-scoped-nav";

export default async function SessionLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ sessionId: string }>;
}) {
  const { sessionId } = await params;
  return (
    <div className="flex h-full flex-col">
      <SessionScopedNav id={sessionId} />
      <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
    </div>
  );
}
