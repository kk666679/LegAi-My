"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { ContractsHeader, ContractsShell, ContractTemplateLibrary, DEFAULT_CONTRACT_TEMPLATES } from "@/components/contracts";

export default function ContractTemplatesPage() {
  const router = useRouter();
  return (
    <ContractsShell
      header={<ContractsHeader title="Contract templates" description="Start from a standard template and customise it for the matter." />}
    >
      <div className="p-4 lg:p-6">
        <ContractTemplateLibrary
          templates={DEFAULT_CONTRACT_TEMPLATES}
          onUse={(t) => router.push(`/legai/contracts/new?template=${encodeURIComponent(t.id)}`)}
        />
      </div>
    </ContractsShell>
  );
}
