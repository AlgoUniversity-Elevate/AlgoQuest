import { useCallback, useEffect, useState } from "react";
import { api, type WeeklyRecap } from "~/lib/api";
import { addDaysIso, mondayOfIso } from "~/lib/utils";

/** Fetches the recap and exposes week navigation plus generateInsight(). */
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

  // No-op while already in flight, so a rapid double-click can't fire twice.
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
