interface SkeletonProps {
  className?: string;
}

function Skeleton({ className = "" }: SkeletonProps) {
  return (
    <div
      className={`animate-pulse rounded-lg bg-slate-700/50 ${className}`}
    />
  );
}

export function KPICardSkeleton() {
  return (
    <div className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60 space-y-4">
      <div className="flex justify-between">
        <Skeleton className="w-10 h-10 rounded-xl" />
        <Skeleton className="w-16 h-6 rounded-lg" />
      </div>
      <div className="space-y-2">
        <Skeleton className="w-24 h-7" />
        <Skeleton className="w-32 h-4" />
      </div>
    </div>
  );
}

export function TableRowSkeleton({ cols = 4 }: { cols?: number }) {
  return (
    <tr>
      {Array.from({ length: cols }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <Skeleton className="h-4 w-full" />
        </td>
      ))}
    </tr>
  );
}

export function CardSkeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60 space-y-3">
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton key={i} className={`h-4 ${i === 0 ? "w-3/4" : "w-full"}`} />
      ))}
    </div>
  );
}

export { Skeleton };
