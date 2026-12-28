"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { DocumentTemplates, type DocumentTemplate } from "@/components/documents";
import { useTranslation } from "@/i18n/hooks/use-translation";

export function TemplatesPage() {
  const router = useRouter();
  const { t } = useTranslation("documents");
  const [templates] = React.useState<DocumentTemplate[]>([]);
  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <h1 className="text-lg font-semibold">{t("title")}</h1>
        <p className="text-xs text-muted-foreground">{t("templates.subtitle")}</p>
      </header>
      <div className="p-4">
        <DocumentTemplates
          templates={templates}
          onSelect={(t) => router.push(`/legai/documents/new?template=${t.id}`)}
        />
      </div>
    </div>
  );
}
