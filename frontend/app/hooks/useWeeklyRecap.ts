import { useCallback, useEffect, useState } from "react";
import { api, type WeeklyRecap } from "~/lib/api";
import { addDaysIso, mondayOfIso } from "~/lib/utils";

/**
 * Fetches the Weekly Learning Recap (GET /api/profile/weekly-recap) and
 * exposes simple previous/next week navigation, plus the explicit
 * generateInsight() action (POST .../weekly-recap/generate) for the current
 * week. The backend is the only source of truth for the data, for what
 * counts as "the current week", and for whether an insight is
 * stale/failed/etc (see WeeklyRecap.aiState) — this hook never infers any
 * of that itself, it only tracks which week is requested and re-fetches.
 */
export function useWeeklyRecap() {
  const currentWeekStart = mondayOfIso(new Date());
  const [requestedWeekStart, setRequestedWeekStart] = useState<string | null>(null);
  const [recap, setRecap] = useState<WeeklyRecap | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (weekStart: string | null) => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.getWeeklyRecap(weekStart ?? undefined);
      setRecap(data);
    } catch {
      setError("We couldn't load your weekly recap right now.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load(requestedWeekStart);
  }, [requestedWeekStart, load]);

  const isCurrentWeek = !recap || recap.weekStart >= currentWeekStart;

  const goToPreviousWeek = useCallback(() => {
    const base = recap?.weekStart ?? currentWeekStart;
    setRequestedWeekStart(addDaysIso(base, -7));
  }, [recap, currentWeekStart]);

  const goToNextWeek = useCallback(() => {
    const base = recap?.weekStart ?? currentWeekStart;
    const next = addDaysIso(base, 7);
    if (next > currentWeekStart) return; // never request a future week
    setRequestedWeekStart(next);
  }, [recap, currentWeekStart]);

  // Explicit, student-triggered generation/refresh — always the current
  // week (requestedWeekStart === null); a no-op while already in flight so
  // a rapid double-click can't fire two requests. The POST itself can take
  // a while (a real AI call, not just a DB read), so isGenerating is a
  // purely client-side "request in flight" flag — there's no separate
  // "generating" signal to poll for here, this one request either resolves
  // or fails.
  const generateInsight = useCallback(async () => {
    if (isGenerating || requestedWeekStart !== null) return;
    setIsGenerating(true);
    try {
      const data = await api.generateWeeklyRecap();
      setRecap(data);
      setError(null);
    } catch {
      setError("We couldn't load your weekly recap right now.");
    } finally {
      setIsGenerating(false);
    }
  }, [isGenerating, requestedWeekStart]);

  return {
    recap,
    isLoading,
    isGenerating,
    error,
    isCurrentWeek,
    goToPreviousWeek,
    goToNextWeek,
    generateInsight,
  };
}
