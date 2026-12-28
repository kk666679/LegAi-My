"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { useMattersList } from "@/components/matters";
import { MattersShell, MattersHeader, MattersNavigation, MattersToolbar, MatterLibrary, type MatterViewMode } from "@/components/matters";

export default function MattersPage() {
  const router = useRouter();
  const { t } = useTranslation("matters");
  const { matters, loading, error, reload } = useMattersList({});
  const [view, setView] = React.useState<MatterViewMode>("table");

  return (
    <MattersShell
      header={<MattersHeader title={t("title")} description={t("subtitle")} />}
      navigation={<MattersNavigation />}
      toolbar={
        <MattersToolbar
          end={
            <button className="rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground" onClick={() => router.push("/legai/matters/new")}>
              {t("newMatter")}
            </button>
          }
        />
      }
    >
      {error && (
        <div className="p-4 text-sm text-destructive">
          {error} <button className="underline" onClick={reload}>{t("messages.retry")}</button>
        </div>
      )}
      <MatterLibrary
        matters={matters}
        loading={loading}
        view={view}
        onViewChange={(v) => setView(v)}
        onOpen={(m) => router.push(`/legai/matters/${m.id}`)}
        emptyAction={{ label: t("empty.noMatters"), onClick: () => router.push("/legai/matters/new") }}
      />
    </MattersShell>
  );
}
