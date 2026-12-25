"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useHITLQueue } from "@/components/hitl";
import { HITLShell, HITLHeader, HITLNavigation, HITLQueue, HITLLoading, HITLError, HITLEmpty } from "@/components/hitl";

export default function HITLPage() {
  const router = useRouter();
  const { requests, loading, error, reload } = useHITLQueue({});

  return (
    <HITLShell
      header={<HITLHeader title="Human Review & Approvals" subtitle="AI outputs requiring human verification" />}
      sidebar={<HITLNavigation />}
    >
      {loading && <HITLLoading />}
      {error && <HITLError message={error} onRetry={reload} />}
      {!loading && !error && (items?.length ?? 0) === 0 && <HITLEmpty />}
      {!loading && !error && (items?.length ?? 0) > 0 && <HITLQueue items={requests as any} />}
    </HITLShell>
  );
}
