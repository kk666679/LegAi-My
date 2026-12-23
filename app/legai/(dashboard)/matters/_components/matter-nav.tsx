"use client";
import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";

const TABS = (id: string) => [
  { href: `/legai/matters/${id}/overview`,   label: "Overview" },
  { href: `/legai/matters/${id}/tasks`,      label: "Tasks" },
  { href: `/legai/matters/${id}/deadlines`,  label: "Deadlines" },
  { href: `/legai/matters/${id}/time`,       label: "Time" },
  { href: `/legai/matters/${id}/billing`,    label: "Billing" },
  { href: `/legai/matters/${id}/documents`,  label: "Documents" },
  { href: `/legai/matters/${id}/parties`,    label: "Parties" },
  { href: `/legai/matters/${id}/team`,       label: "Team" },
  { href: `/legai/matters/${id}/notes`,      label: "Notes" },
  { href: `/legai/matters/${id}/conflicts`,  label: "Conflicts" },
  { href: `/legai/matters/${id}/permissions`, label: "Permissions" },
  { href: `/legai/matters/${id}/ai`,         label: "AI" },
  { href: `/legai/matters/${id}/activity`,   label: "Activity" },
  { href: `/legai/matters/${id}/analytics`,  label: "Analytics" },
];

export function MatterScopedNav({ id }: { id: string }) {
  const pathname = usePathname();
  const tabs = TABS(id);
  const active = tabs.find((t) => pathname.startsWith(t.href))?.href ?? tabs[0]!.href;
  return (
    <div className="border-b border-border/60 px-3">
      <Tabs value={active}>
        <TabsList className="h-auto flex-wrap gap-1 bg-transparent p-0">
          {tabs.map((t) => (
            <TabsTrigger key={t.href} value={t.href} asChild className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent">
              <Link href={t.href}>{t.label}</Link>
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
    </div>
  );
}
