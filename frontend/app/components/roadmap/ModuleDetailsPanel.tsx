// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { ArrowRight, CheckCircle, PlayCircle, Circle } from "lucide-react";
import type { CurriculumModule, CurriculumLesson } from "~/lib/api";
import { getModuleStatus, getModuleProgress, isLessonComplete } from "~/lib/roadmap";
import { MODULE_STATUS_META, getDisplayStatus } from "~/lib/roadmapStatus";

interface ModuleDetailsPanelProps {
  module: CurriculumModule | null;
  /** Needed to resolve the four-state badge (raw status + current-ness). */
  currentModuleId: number | null;
  /** Learner's next incomplete lesson — not derived from `module`. */
  nextLesson: CurriculumLesson | null;
  isCourseComplete: boolean;
  /** Jumps to a lesson and switches back to the lesson view. */
  onSelectLesson: (lessonId: number) => void;
  /** Switches back to the lesson view without changing the loaded lesson. */
  onBackToLesson: () => void;
  /** "card": desktop card chrome. "sheet": flush padding for the mobile drawer. */
  variant?: "card" | "sheet";
}

function LessonRow({
  lesson,
  isNext,
  onSelect,
}: {
  lesson: CurriculumLesson;
  isNext: boolean;
  onSelect: () => void;
}) {
  const completed = isLessonComplete(lesson);
  const Icon = completed ? CheckCircle : isNext ? PlayCircle : Circle;
  const iconClass = completed ? "text-green-500" : isNext ? "text-primary" : "text-muted";

  return (
    <button
      type="button"
      onClick={onSelect}
      className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg hover:bg-surface-2 transition-colors group text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
    >
      <Icon className={`w-4 h-4 shrink-0 ${iconClass}`} />
      <span
        className={`text-sm truncate ${
          isNext ? "text-foreground font-medium" : "text-muted group-hover:text-foreground"
        }`}
      >
        {lesson.title}
      </span>
    </button>
  );
}

export function ModuleDetailsPanel({
  module,
  currentModuleId,
  nextLesson,
  isCourseComplete,
  onSelectLesson,
  onBackToLesson,
  variant = "card",
}: ModuleDetailsPanelProps) {
  if (!module) {
    // RoadmapMobileDrawer never passes a null module, so "sheet" needs no empty-state copy.
    if (variant !== "card") return null;
    return (
      <div className="rounded-2xl border border-border bg-surface-1 px-6 py-10 text-center">
        <p className="text-sm text-muted">Select a module to see details.</p>
      </div>
    );
  }

  const status = getDisplayStatus(getModuleStatus(module), module.id === currentModuleId);
  const { label, icon: StatusIcon, textClass } = MODULE_STATUS_META[status];
  const moduleProgress = getModuleProgress(module);

  const showContinueButton = isCourseComplete || nextLesson !== null;

  return (
    <div className={variant === "card" ? "rounded-2xl border border-border bg-surface-1 px-6 py-6" : "px-5 py-5"}>
      {/* Header */}
      <div className="flex items-center gap-2 mb-1.5">
        <StatusIcon className={`w-4 h-4 shrink-0 ${textClass}`} />
        <span className={`text-xs font-semibold ${textClass}`}>{label}</span>
      </div>
      <h3 className="font-bold text-foreground text-lg mb-2">{module.title}</h3>
      {module.description && (
        <p className="text-sm text-muted mb-4 leading-relaxed">{module.description}</p>
      )}

      {/* Module progress */}
      {moduleProgress.totalLessons > 0 && (
        <div className="mb-5">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-muted">Module Progress</span>
            <span className="text-xs font-bold text-primary">{moduleProgress.percent}%</span>
          </div>
          <div
            role="progressbar"
            aria-valuenow={moduleProgress.percent}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={`${module.title} progress`}
            className="w-full bg-surface-2 rounded-full h-1.5"
          >
            <div
              className="h-full bg-primary rounded-full transition-all duration-500 motion-reduce:transition-none"
              style={{ width: `${Math.min(moduleProgress.percent, 100)}%` }}
            />
          </div>
        </div>
      )}

      {/* Lesson list */}
      {module.lessons.length > 0 ? (
        <div className="space-y-0.5 mb-5 -mx-1">
          {module.lessons.map((lesson) => (
            <LessonRow
              key={lesson.id}
              lesson={lesson}
              isNext={nextLesson?.id === lesson.id}
              onSelect={() => onSelectLesson(lesson.id)}
            />
          ))}
        </div>
      ) : (
        <p className="text-sm text-muted mb-5">No lessons in this module yet.</p>
      )}

      {/* Continue Learning / Review Course */}
      {showContinueButton && (
        <button
          type="button"
          onClick={() =>
            isCourseComplete ? onBackToLesson() : onSelectLesson(nextLesson!.id)
          }
          className="inline-flex items-center gap-2 w-full justify-center bg-primary hover:bg-primary/90 text-white font-semibold text-sm px-4 py-2.5 rounded-xl transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background"
        >
          {isCourseComplete ? "Review Course" : "Continue Learning"}
          <ArrowRight className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}
