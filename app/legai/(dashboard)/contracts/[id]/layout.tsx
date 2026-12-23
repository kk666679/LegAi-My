import * as React from "react";
import { ContractScopedNav } from "../_components/contract-nav";

export default async function ContractLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <div className="flex h-full flex-col">
      <ContractScopedNav id={id} />
      <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
    </div>
  );
}
