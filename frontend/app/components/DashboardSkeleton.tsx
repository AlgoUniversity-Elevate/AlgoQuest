// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Container, Section } from "~/components/ui";

function SkeletonBox({ className }: { className?: string }) {
  return (
    <div className={`rounded bg-zinc-800 animate-pulse ${className ?? ""}`} />
  );
}

function StatCardSkeleton() {
  return (
    <div className="rounded-2xl bg-card border border-border p-6">
      <div className="flex items-center gap-4">
        <div className="w-12 h-12 rounded-xl bg-zinc-800 animate-pulse shrink-0" />
        <div className="flex-1 min-w-0">
          <SkeletonBox className="h-8 w-10 mb-1" />
          <SkeletonBox className="h-4 w-28" />
        </div>
      </div>
    </div>
  );
}

function CourseCardSkeleton() {
  return (
    <div className="rounded-2xl bg-card border border-border overflow-hidden">
      <div className="h-28 bg-zinc-800 animate-pulse" />
      <div className="p-5">
        <SkeletonBox className="h-6 w-3/4 mb-1" />
        <SkeletonBox className="h-4 w-24 mb-3" />
        <SkeletonBox className="h-4 w-full mb-1.5" />
        <SkeletonBox className="h-4 w-2/3 mb-4" />
        <div className="flex items-center justify-between">
          <SkeletonBox className="h-4 w-24" />
          <SkeletonBox className="h-8 w-28 rounded-lg" />
        </div>
      </div>
    </div>
  );
}

export function CourseCardsSkeleton() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {[0, 1, 2].map((i) => (
        <CourseCardSkeleton key={i} />
      ))}
    </div>
  );
}

export function DashboardSkeleton() {
  return (
    <div className="min-h-screen bg-background">
      <div className="bg-surface-1 border-b border-border">
        <Container>
          <div className="h-16 flex items-center">
            <SkeletonBox className="h-8 w-40" />
          </div>
        </Container>
      </div>

      <Section padding="lg">
        <Container>
          <div className="mb-8">
            <SkeletonBox className="h-9 w-72 mb-2" />
            <SkeletonBox className="h-5 w-52" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </div>

          <SkeletonBox className="h-7 w-32 mb-4" />

          <CourseCardsSkeleton />
        </Container>
      </Section>
    </div>
  );
}
