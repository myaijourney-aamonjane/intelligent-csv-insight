import React from 'react';

// ─── Base shimmer block ───────────────────────────────────────────────────────
export function Skeleton({ className = '' }: { className?: string }) {
    return (
        <div
            className={`rounded-lg bg-surface-container-high animate-pulse ${className}`}
        />
    );
}

// ─── Stat card skeleton ───────────────────────────────────────────────────────
export function SkeletonStatCard() {
    return (
        <div className="stat-card">
            <Skeleton className="w-12 h-12 rounded-xl" />
            <div className="space-y-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-6 w-16" />
            </div>
        </div>
    );
}

// ─── Dataset row skeleton ─────────────────────────────────────────────────────
export function SkeletonDatasetRow() {
    return (
        <div className="card p-5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-4 flex-1">
                <Skeleton className="w-10 h-10 rounded-xl shrink-0" />
                <div className="space-y-2 flex-1">
                    <Skeleton className="h-4 w-48" />
                    <Skeleton className="h-3 w-32" />
                </div>
            </div>
            <div className="flex items-center gap-2">
                <Skeleton className="h-6 w-20 rounded-full" />
                <Skeleton className="h-8 w-24 rounded-lg" />
                <Skeleton className="h-8 w-8 rounded-lg" />
                <Skeleton className="h-8 w-8 rounded-lg" />
            </div>
        </div>
    );
}

// ─── History row skeleton ─────────────────────────────────────────────────────
export function SkeletonHistoryRow() {
    return (
        <div className="card p-5 flex items-center justify-between gap-4">
            <div className="flex items-start gap-4 flex-1">
                <Skeleton className="w-10 h-10 rounded-xl shrink-0" />
                <div className="space-y-2 flex-1">
                    <Skeleton className="h-4 w-64" />
                    <div className="flex gap-4">
                        <Skeleton className="h-3 w-20" />
                        <Skeleton className="h-3 w-12" />
                        <Skeleton className="h-5 w-16 rounded-full" />
                    </div>
                </div>
            </div>
            <div className="flex gap-2">
                <Skeleton className="h-8 w-16 rounded-lg" />
                <Skeleton className="h-8 w-8 rounded-lg" />
            </div>
        </div>
    );
}

// ─── Table skeleton ───────────────────────────────────────────────────────────
export function SkeletonTableRows({ cols = 5, rows = 8 }: { cols?: number; rows?: number }) {
    return (
        <>
            {Array.from({ length: rows }).map((_, rIdx) => (
                <tr key={rIdx} className="border-b border-outline-variant">
                    {Array.from({ length: cols }).map((_, cIdx) => (
                        <td key={cIdx} className="px-4 py-3">
                            <Skeleton className={`h-3 ${cIdx === 0 ? 'w-24' : 'w-16'}`} />
                        </td>
                    ))}
                </tr>
            ))}
        </>
    );
}
