"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useMattersList } from "@/components/matters";
import { MattersShell, MattersHeader, MattersNavigation, MattersToolbar, MatterLibrary } from "@/components/matters";

export default function MattersPage() {
  const router = useRouter();
  const { matters, loading, error, reload } = useMattersList({});
  const [view, setView] = React.useState<"grid" | "list" | "table">("table");

  return (
    <MattersShell
      header={<MattersHeader title="Matters" subtitle="All matters in your workspace" />}
      navigation={<MattersNavigation />}
      toolbar={
        <MattersToolbar
          end={
            <button
              className="rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground"
              onClick={() => router.push("/legai/matters/new")}
            >
              New matter
            </button>
          }
        />
      }
    >
      {error && (
        <div className="p-4 text-sm text-destructive">
          {error} <button className="underline" onClick={reload}>Retry</button>
        </div>
      )}
      <MatterLibrary
        matters={matters}
        loading={loading}
        view={view}
        onViewChange={setView}
        onOpen={(m) => router.push(`/legai/matters/${m.id}`)}
        emptyAction={{ label: "Create matter", onClick: () => router.push("/legai/matters/new") }}
      />
    </MattersShell>
  );
}
