import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="container py-10 lg:py-14 space-y-6">
      <Skeleton className="h-12 w-2/3 max-w-xl" />
      <Skeleton className="h-6 w-1/2 max-w-md" />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px] mt-6">
        <Skeleton className="h-[420px]" />
        <Skeleton className="h-[260px]" />
      </div>
    </div>
  );
}
