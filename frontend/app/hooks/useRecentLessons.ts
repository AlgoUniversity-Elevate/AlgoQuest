import { useState, useEffect, useCallback } from "react";
import { api } from "../lib/api";

export interface RecentLesson {
  lessonId: number;
  lessonTitle: string;
  lessonUrl: string;
  moduleId?: number;
  cohortSlug: string;
  cohortName: string;
  type: string;
  viewedAt: number;
}

const STORAGE_KEY = "algoquest_recent_lessons_v1";
const MAX_LESSONS = 5;

export function useRecentLessons() {
  const [recentLessons, setRecentLessons] = useState<RecentLesson[]>([]);

  const loadLessons = useCallback(async () => {
    if (typeof window === "undefined") return;
    
    // 1. Immediately load from localStorage for fast UI
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed)) {
          setRecentLessons(parsed.slice(0, MAX_LESSONS));
        }
      }
    } catch (e) {
      console.error("Failed to parse recent lessons from localStorage", e);
      localStorage.removeItem(STORAGE_KEY);
      setRecentLessons([]);
    }

    // 2. Fetch truth from backend asynchronously (hybrid approach)
    try {
      const backendLessons = await api.getRecentLessons();
      if (backendLessons && Array.isArray(backendLessons)) {
        setRecentLessons(backendLessons);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(backendLessons));
      }
    } catch (e) {
      console.error("Failed to fetch recent lessons from backend", e);
    }
  }, []);

  // Initial load
  useEffect(() => {
    loadLessons();
  }, [loadLessons]);

  // Synchronize across browser tabs
  useEffect(() => {
    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY) {
        loadLessons();
      }
    };
    window.addEventListener("storage", handleStorageChange);
    return () => window.removeEventListener("storage", handleStorageChange);
  }, [loadLessons]);

  const addRecentLesson = useCallback((lesson: Omit<RecentLesson, "viewedAt">) => {
    setRecentLessons((prev) => {
      const filtered = prev.filter((l) => l.lessonId !== lesson.lessonId || l.cohortSlug !== lesson.cohortSlug);
      
      const newLesson: RecentLesson = {
        ...lesson,
        viewedAt: Date.now(),
      };
      
      const updated = [newLesson, ...filtered].slice(0, MAX_LESSONS);
      
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch (e) {
        console.error("Failed to save recent lessons to localStorage", e);
      }
      
      return updated;
    });

    // Fire background sync to backend
    api.syncRecentLesson(lesson.lessonId, lesson.cohortSlug);
  }, []);

  return { recentLessons, addRecentLesson };
}
