// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useMemo, useRef } from "react";
import type { CurriculumModule } from "~/lib/api";
import { getModuleStatus } from "~/lib/roadmap";
import { getDisplayStatus, type DisplayStatus } from "~/lib/roadmapStatus";
import { RoadmapNode } from "./RoadmapNode";
import { RoadmapConnector } from "./RoadmapConnector";

interface RoadmapTimelineProps {
  /** Already sorted by module order — see getSortedModules in ~/lib/roadmap. */
  modules: CurriculumModule[];
  currentModuleId: number | null;
  selectedModuleId: number | null;
  onSelectModule: (moduleId: number) => void;
}

/** Straight single-axis path — nodes stay fixed; RoadmapConnector draws the curve around them. */
export function RoadmapTimeline({
  modules,
  currentModuleId,
  selectedModuleId,
  onSelectModule,
}: RoadmapTimelineProps) {
  const currentNodeRef = useRef<HTMLButtonElement>(null);
  const hasAutoScrolledRef = useRef(false);

  // Scrolls the current module into view once, on first render only.
  useEffect(() => {
    if (hasAutoScrolledRef.current || !currentNodeRef.current) return;
    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    currentNodeRef.current.scrollIntoView({
      block: "center",
      behavior: prefersReducedMotion ? "auto" : "smooth",
    });
    hasAutoScrolledRef.current = true;
  }, [currentModuleId]);

  // Raw completion-based status, computed once and reused.
  const statuses = useMemo(() => modules.map(getModuleStatus), [modules]);

  // Combines raw status + currentModuleId into the four visual states via getDisplayStatus.
  const displayStatuses = useMemo<DisplayStatus[]>(
    () => modules.map((m, i) => getDisplayStatus(statuses[i], m.id === currentModuleId)),
    [modules, statuses, currentModuleId],
  );

  return (
    <div className="relative py-4">
      {/* Connectors (z-0) sit below the node column (z-10); desktop inset gives the S-curve real room without page overflow. */}
      <div className="absolute left-0 top-0 bottom-0 z-0 w-20 sm:hidden">
        <RoadmapConnector statuses={displayStatuses} amplitude={0} centerX={50} />
      </div>
      <div className="absolute left-0 top-0 bottom-0 z-0 w-[360px] hidden sm:block">
        <RoadmapConnector statuses={displayStatuses} amplitude={25} centerX={50} />
      </div>

      <div className="relative z-10 flex flex-col gap-10 sm:gap-[87px] sm:pl-[120px]">
        {modules.map((module, index) => {
          const isCurrent = module.id === currentModuleId;
          const isSelected = module.id === selectedModuleId;
          return (
            <RoadmapNode
              key={module.id}
              ref={isCurrent ? currentNodeRef : undefined}
              module={module}
              status={displayStatuses[index]}
              index={index}
              isSelected={isSelected}
              onSelect={() => onSelectModule(module.id)}
            />
          );
        })}
      </div>
    </div>
  );
}
