"use client";

import * as React from "react";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/shared";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function ModulePage() {
  const params = useParams<{ slug: string[] }>();
  const slug = params?.slug ?? [];
  const title = slug
    .map((s) => s.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()))
    .join(" / ") || "Workspace";

  return (
    <div className="space-y-6">
      <PageHeader title={title} description="Integrated workspace module." />
      <Card>
        <CardHeader><CardTitle className="text-base">Module status</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>This module is connected to the application shell and navigation. Backend integration and advanced workflows are available through the linked services.</p>
          <p className="text-xs">Route: /legai/{slug.join("/")}</p>
        </CardContent>
      </Card>
    </div>
  );
}
