"use client";
import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useTranslation } from "@/i18n/hooks/use-translation";

const TABS = (id: string) => [
  { href: `/documents/${id}/preview`,     label: "tabs.preview" },
  { href: `/documents/${id}/analysis`,    label: "tabs.analysis" },
  { href: `/documents/${id}/versions`,    label: "tabs.versions" },
  { href: `/documents/${id}/comparison`,  label: "tabs.comparison" },
  { href: `/documents/${id}/comments`,    label: "tabs.comments" },
  { href: `/documents/${id}/activity`,    label: "tabs.activity" },
  { href: `/documents/${id}/permissions`, label: "tabs.permissions" },
  { href: `/documents/${id}/studio`,      label: "tabs.studio" },
];

export function DocumentScopedNav({ id }: { id: string }) {
  const { t } = useTranslation("documents");
  const pathname = usePathname();
  const tabs = TABS(id);
  const active = tabs.find((t) => pathname.startsWith(t.href))?.href ?? tabs[0]?.href ?? "";
  return (
    <div className="border-b border-border/60 px-3">
      <Tabs value={active}>
        <TabsList className="h-auto gap-1 bg-transparent p-0">
          {tabs.map(tab => (
            <TabsTrigger
              key={tab.href}
              value={tab.href}
              asChild
              className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent"
            >
              <Link href={tab.href}>{t(tab.label)}</Link>
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
    </div>
  );
}
