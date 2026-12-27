import { DashboardSkeleton } from "@/components/shared/PageSkeleton";

export default function Loading() {
  return (
    <main className="space-y-6 p-4 sm:p-6 lg:p-8">
      <DashboardSkeleton />
    </main>
  );
}
