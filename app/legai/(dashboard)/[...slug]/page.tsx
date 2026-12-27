"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/shared";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

const QUICK_LINKS = [
  { href: "/legai", label: "Workspace", icon: null },
  { href: "/legai/matters", label: "Matters", icon: null },
  { href: "/legai/documents", label: "Documents", icon: null },
  { href: "/legai/research", label: "Research", icon: null },
  { href: "/legai/hitl", label: "Tasks & approvals", icon: null },
  { href: "/legai/settings", label: "Settings", icon: null },
];

export default function ModulePage() {
  const { slug } = useParams<{ slug: string[] }>();
  const path = slug?.length ? "/" + slug.join("/") : "";

  return (
    <main className="space-y-6 p-4 sm:p-6 lg:p-8 max-w-3xl">
      <PageHeader
        title="Page not found"
        description={
          path ? `The page “${path}” doesn't exist.` : "The requested page could not be found."
        }
      />
      <Card>
        <CardHeader>
          <AlertTitle>Not available</AlertTitle>
        </CardHeader>
        <CardContent>
          <Alert variant="destructive">
            <AlertTitle>Page not found</AlertTitle>
            <AlertDescription>
              The page you requested doesn't exist. Return to the workspace or
              use the navigation above to find what you need.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Quick links</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {QUICK_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="flex items-center gap-3 rounded-lg border border-border/60 p-3 hover:bg-muted/50 transition"
            >
              <span className="text-sm font-medium">{link.label}</span>
            </Link>
          ))}
        </CardContent>
      </Card>
    </main>
  );
}
