"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { DEFAULT_TEMPLATES, TemplateLibrary } from "@/components/automation";

export function TemplatesGalleryPage() {
  const router = useRouter();
  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <h1 className="text-lg font-semibold">Templates</h1>
        <p className="text-xs text-muted-foreground">Start from a tested workflow and customize it in the builder.</p>
      </header>
      <div className="min-h-0 flex-1 p-4 lg:p-6">
        <div className="rounded-lg border border-border/60 bg-background">
          <TemplateLibrary
            templates={DEFAULT_TEMPLATES}
            onUse={(t) => router.push(`/legai/automations/new?template=${encodeURIComponent(t.id)}`)}
            className="h-full max-h-[calc(100dvh-14rem)]"
          />
        </div>
      </div>
    </div>
  );
}
