"use client";
import * as React from "react";
import { ContractsShell, ContractsHeader, ClauseLibrary, type ContractClause } from "@/components/contracts";
import { Card } from "@/components/ui/card";

const SAMPLE: ContractClause[] = [
  { id: "c1", contractId: "sample", heading: "Limitation of liability", body: "Each party's aggregate liability shall not exceed the fees paid in the preceding 12 months.", category: "liability" },
  { id: "c2", contractId: "sample", heading: "Confidentiality", body: "Each party shall keep confidential information strictly confidential and use it only for the purpose of this agreement.", category: "confidentiality" },
  { id: "c3", contractId: "sample", heading: "Governing law", body: "This agreement is governed by the laws of Malaysia and the parties submit to the courts of Kuala Lumpur.", category: "governing-law" },
  { id: "c4", contractId: "sample", heading: "Termination for convenience", body: "Either party may terminate this agreement for convenience on 60 days' written notice.", category: "termination" },
  { id: "c5", contractId: "sample", heading: "PDPA compliance", body: "Each party shall comply with the Personal Data Protection Act 2010 in processing personal data.", category: "data-protection" },
];

export default function ClauseLibraryPage() {
  return (
    <ContractsShell header={<ContractsHeader title="Clause library" description="Reusable clause references. (Sample clauses shown; connect to your clause store to manage firm clauses.)" />}>
      <div className="p-4 lg:p-6 space-y-4">
        <ClauseLibrary clauses={SAMPLE} />
        <Card className="p-3 text-xs text-muted-foreground">Tip: run AI analysis on a contract to extract its clauses, then promote approved clauses into the firm library.</Card>
      </div>
    </ContractsShell>
  );
}
