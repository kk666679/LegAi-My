import Link from "next/link";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/shared/PageHeader";

export default function NotFound() {
  return (
    <main className="space-y-4 p-4 sm:p-6 lg:p-8 max-w-xl">
      <PageHeader
        title="Page not found"
        description="The page you requested could not be found."
      />
      <div className="flex gap-2">
        <Link href="/legai">
          <Button variant="outline">Return to workspace</Button>
        </Link>
      </div>
    </main>
  );
}
