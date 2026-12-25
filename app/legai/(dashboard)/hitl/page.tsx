"use client";

import * as React from "react";
import { useHITLQueue } from "@/components/hitl";
import { HITLShell, HITLHeader, HITLNavigation, HITLQueue, HITLLoading, HITLError, HITLEmpty } from "@/components/hitl";

export default function HITLPage() {
  const { requests, loading, error, reload } = useHITLQueue({});

  return (
    <HITLShell
      header={<HITLHeader title="Human Review & Approvals" description="AI outputs requiring human verification" />}
      sidebar={<HITLNavigation />}
    >
      {loading && <HITLLoading />}
      {error && <HITLError description={error} onRetry={reload} />}
      {!loading && !error && (requests?.length ?? 0) === 0 && <HITLEmpty />}
      {!loading && !error && (requests?.length ?? 0) > 0 && (
        <HITLQueue requests={requests} onOpen={() => {}} />
      )}
    </HITLShell>
  );
}
