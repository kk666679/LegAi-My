"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/shared";

export default function Error({
  error,
  reset,
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <main className="space-y-4 p-4 sm:p-6 lg:p-8 max-w-xl">
      <PageHeader
        title="Something went wrong"
        description={
          (error as Error).message ?? "Unable to load this page."
        }
      />
      <div className="flex gap-2 sm:flex-row sm:items-center justify-between">
        <Button onClick={reset}>Try again</Button>
        <Link href="/legai">
          <Button variant="outline">Return to workspace</Button>
        </Link>
      </div>
    </main>
  );
}
