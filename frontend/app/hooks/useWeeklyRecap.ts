import { useCallback, useEffect, useState } from "react";
import { api, type WeeklyRecap } from "~/lib/api";
import { addDaysIso, mondayOfIso } from "~/lib/utils";

/**
 * Fetches the Weekly Learning Recap and exposes previous/next week
 * navigation, plus generateInsight() (POST .../weekly-recap/generate) for
 * the current week. The backend is the only source of truth for the data
 * and for aiState -- this hook never infers staleness itself, it only
 * tracks which week is requested and re-fetches.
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

  // Always targets the current week; a no-op while already in flight so a
  // rapid double-click can't fire twice. isGenerating is a client-side flag
  // -- the POST is a real AI call, with no separate signal to poll for.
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
