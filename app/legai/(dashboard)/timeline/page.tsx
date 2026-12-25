"use client";

import LegalTimeline from "@/components/timeline/LegalTimeline";
import { PageHeader } from "@/components/shared";

export default function TimelinePage() {
  return (
    <div className="space-y-4">
      <PageHeader title="Legal Timeline" description="Chronological regulatory and legal developments." />
      <LegalTimeline />
    </div>
  );
}
