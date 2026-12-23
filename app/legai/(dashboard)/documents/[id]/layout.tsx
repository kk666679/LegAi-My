import * as React from "react";
import { DocumentScopedNav } from "../_components/document-nav";

export default async function DocumentLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <div className="flex h-full flex-col">
      <DocumentScopedNav id={id} />
      <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
    </div>
  );
}
