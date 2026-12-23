// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import type { CurriculumLesson, CurriculumModule, CurriculumResponse } from "~/lib/api";
import {
  getCurrentModule,
  getModuleProgress,
  getModuleStatus,
  getNextLesson,
  getOverallProgress,
  getSelectedModule,
  getSortedModules,
  isLessonComplete,
} from "~/lib/roadmap";

function lesson(id: number, order: number, completed = false): CurriculumLesson {
  return {
    id,
    title: `Lesson ${id}`,
    order,
    lessonType: "notes",
    isFreePreview: false,
    completed,
  };
}

function module(id: number, order: number, lessons: CurriculumLesson[]): CurriculumModule {
  return {
    id,
    title: `Module ${id}`,
    description: "",
    order,
    isPublished: true,
    durationSeconds: 0,
    batches: [],
    lessons,
  };
}

function curriculum(modules: CurriculumModule[]): CurriculumResponse {
  return {
    cohort: { id: 1, name: "Test", slug: "test" },
    isEnrolled: true,
    modules,
  };
}

describe("roadmap derivation helpers", () => {
  it("sorts modules and lessons without mutating source arrays", () => {
    const secondLesson = lesson(2, 2);
    const firstLesson = lesson(1, 1);
    const secondModule = module(2, 2, [secondLesson]);
    const firstModule = module(1, 1, [firstLesson]);
    const data = curriculum([secondModule, firstModule]);

    const sorted = getSortedModules(data);

    expect(sorted.map((item) => item.id)).toEqual([1, 2]);
    expect(sorted[0].lessons.map((item) => item.id)).toEqual([1]);
    expect(data.modules.map((item) => item.id)).toEqual([2, 1]);
  });

  it("derives module and overall progress for complete, partial, and empty modules", () => {
    expect(isLessonComplete(lesson(1, 1, true))).toBe(true);
    expect(isLessonComplete(lesson(2, 2))).toBe(false);

    expect(getModuleStatus(module(1, 1, []))).toBe("upcoming");
    expect(getModuleStatus(module(1, 1, [lesson(1, 1)]))).toBe("upcoming");
    expect(getModuleStatus(module(1, 1, [lesson(1, 1, true), lesson(2, 2)]))).toBe("in-progress");
    expect(getModuleStatus(module(1, 1, [lesson(1, 1, true), lesson(2, 2, true)]))).toBe("completed");

    expect(getModuleProgress(module(1, 1, [lesson(1, 1, true), lesson(2, 2)]))).toEqual({
      percent: 50,
      completedLessons: 1,
      totalLessons: 2,
    });
    expect(getOverallProgress(curriculum([
      module(1, 1, [lesson(1, 1, true)]),
      module(2, 2, [lesson(2, 2)]),
    ]))).toEqual({ percent: 50, completedLessons: 1, totalLessons: 2 });
  });

  it("selects the first incomplete module and falls back to the last completed module", () => {
    const completed = module(1, 1, [lesson(1, 1, true)]);
    const partial = module(2, 2, [lesson(2, 2, true), lesson(3, 3)]);
    const upcoming = module(3, 3, [lesson(4, 1)]);

    expect(getCurrentModule(curriculum([completed, partial, upcoming]))?.id).toBe(2);
    expect(getSelectedModule(curriculum([completed, partial, upcoming]), 3)?.id).toBe(3);
    expect(getSelectedModule(curriculum([completed, partial, upcoming]), 999)?.id).toBe(2);
    expect(getCurrentModule(curriculum([completed]))?.id).toBe(1);
    expect(getCurrentModule(curriculum([]))).toBeNull();
  });

  it("finds the next incomplete lesson in module and lesson order", () => {
    const data = curriculum([
      module(2, 2, [lesson(3, 1)]),
      module(1, 1, [lesson(2, 2), lesson(1, 1, true)]),
    ]);

    expect(getNextLesson(data)?.id).toBe(2);
    expect(getNextLesson(curriculum([
      module(1, 1, [lesson(1, 1, true)]),
    ]))).toBeNull();
  });
});
