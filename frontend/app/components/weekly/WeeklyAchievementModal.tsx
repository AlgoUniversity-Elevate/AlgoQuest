import { useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "framer-motion";
import {
  X,
  Loader2,
  Calendar,
  BookOpen,
  HelpCircle,
  Flame,
  Clock,
  Trophy,
  Target,
  Sunrise,
  type LucideIcon,
} from "lucide-react";
import { api, type WeeklySummary, type WeeklyAchievement } from "~/lib/api";

const ACHIEVEMENT_META: Record<
  string,
  { name: string; description: string; icon: LucideIcon; color: string }
> = {
  first_step: {
    name: "First Step",
    description: "Completed your first lesson",
    icon: Target,
    color: "text-cyan-400",
  },
  week_warrior: {
    name: "Week Warrior",
    description: "Maintained a 7-day learning streak",
    icon: Flame,
    color: "text-orange-400",
  },
  month_champion: {
    name: "Month Champion",
    description: "Maintained a 30-day learning streak",
    icon: Trophy,
    color: "text-purple-400",
  },
  early_bird: {
    name: "Early Bird",
    description: "Enrolled within the first week of cohort start",
    icon: Sunrise,
    color: "text-amber-400",
  },
};

// Date-only strings (YYYY-MM-DD) parsed as local time — new Date(iso) would
// read them as UTC midnight and can roll back a day in negative-offset zones.
function parseLocalDate(iso: string): Date {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

function formatWeekRange(startIso: string, endIso: string): string {
  const fmt = (iso: string) =>
    parseLocalDate(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  return `${fmt(startIso)} – ${fmt(endIso)}`;
}

function isEmptyWeek(data: WeeklySummary): boolean {
  return (
    data.lessonsCompleted === 0 &&
    data.quizzesAttempted === 0 &&
    data.achievements.length === 0
  );
}

function StatTile({
  icon,
  iconBg,
  value,
  label,
}: {
  icon: ReactNode;
  iconBg: string;
  value: string;
  label: string;
}) {
  return (
    <div className="rounded-xl border border-border bg-surface-2/50 p-3 flex flex-col gap-1.5">
      <div className={`w-7 h-7 rounded-lg ${iconBg} flex items-center justify-center`}>
        {icon}
      </div>
      <p className="text-lg font-bold text-foreground leading-none">{value}</p>
      <p className="text-[10px] text-muted uppercase tracking-wide font-semibold">
        {label}
      </p>
    </div>
  );
}

function AchievementRow({ achievement }: { achievement: WeeklyAchievement }) {
  const meta = ACHIEVEMENT_META[achievement.id];
  const Icon = meta?.icon ?? Trophy;
  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface-2/40 p-3">
      <div className="w-8 h-8 rounded-lg bg-surface-3 flex items-center justify-center shrink-0">
        <Icon className={`w-4 h-4 ${meta?.color ?? "text-yellow-400"}`} />
      </div>
      <div className="min-w-0">
        <p className="text-sm font-medium text-foreground">
          {meta?.name ?? "Achievement Unlocked"}
        </p>
        {meta?.description && (
          <p className="text-xs text-muted">{meta.description}</p>
        )}
      </div>
    </div>
  );
}

export function WeeklyAchievementModal({ onClose }: { onClose: () => void }) {
  const [data, setData] = useState<WeeklySummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);

  // Fetch happens once, on mount — this component is only ever mounted while
  // the modal is open (AnimatePresence in profile.tsx owns that), so a plain
  // mount-effect is exactly "fetch when the modal opens."
  useEffect(() => {
    let cancelled = false;
    api
      .getWeeklySummary()
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch(() => {
        if (!cancelled) setError(true);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [onClose]);

  // Move focus into the dialog on open. Focus restoration back to the
  // launcher button on close is handled by the parent (profile.tsx), which
  // is the only place that still holds a reference to that button.
  useEffect(() => {
    dialogRef.current?.focus();
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <motion.div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="weekly-recap-modal-title"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        onClick={(e) => e.stopPropagation()}
        className="relative w-full max-w-lg bg-surface-1 border border-border rounded-2xl shadow-2xl max-h-[90vh] overflow-y-auto focus:outline-none"
      >
        <div className="sticky top-0 bg-surface-1 border-b border-border px-6 py-4 flex items-center justify-between rounded-t-2xl z-10">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-primary" />
            <h2
              id="weekly-recap-modal-title"
              className="text-lg font-semibold text-foreground"
            >
              Weekly Learning Recap
            </h2>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            className="text-muted hover:text-foreground transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <Loader2 className="w-6 h-6 animate-spin text-primary mb-3" />
              <p className="text-sm text-muted">Loading your recap…</p>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <p className="text-sm text-muted">
                Couldn&apos;t load your recap right now. Please try again later.
              </p>
            </div>
          ) : data && isEmptyWeek(data) ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <BookOpen className="w-8 h-8 text-muted mb-3" />
              <p className="text-sm font-semibold text-foreground mb-1">
                No activity yet this week
              </p>
              <p className="text-xs text-muted max-w-xs">
                Complete a lesson or take a quiz to start building this
                week&apos;s recap.
              </p>
            </div>
          ) : data ? (
            <div className="space-y-6">
              <p className="text-xs text-muted">
                {formatWeekRange(data.weekStart, data.weekEnd)}
              </p>

              <div className="grid grid-cols-2 gap-3">
                <StatTile
                  icon={<BookOpen className="w-4 h-4 text-green-400" />}
                  iconBg="bg-green-500/10"
                  value={String(data.lessonsCompleted)}
                  label="Lessons"
                />
                <StatTile
                  icon={<HelpCircle className="w-4 h-4 text-blue-400" />}
                  iconBg="bg-blue-500/10"
                  value={String(data.quizzesAttempted)}
                  label="Quizzes"
                />
                <StatTile
                  icon={<Flame className="w-4 h-4 text-orange-400" />}
                  iconBg="bg-orange-500/10"
                  value={String(data.currentStreak)}
                  label="Day Streak"
                />
                <StatTile
                  icon={<Clock className="w-4 h-4 text-purple-400" />}
                  iconBg="bg-purple-500/10"
                  value={`${data.estimatedStudyMinutes}m`}
                  label="Est. Study Time"
                />
              </div>

              {data.achievements.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
                    <Trophy className="w-4 h-4 text-yellow-400" />
                    Achievements this week
                  </h3>
                  <div className="space-y-2">
                    {data.achievements.map((achievement) => (
                      <AchievementRow key={achievement.id} achievement={achievement} />
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : null}
        </div>
      </motion.div>
    </div>
  );
}
