import { useState } from "react";

// Convert badge name to the slug used in /badges/*.svg filenames.
// "First Step" → "first-step" | "Half Way There" → "half-way-there"
export function badgeNameToSlug(name: string): string {
  return name
    .toLowerCase()
    .replace(/\s+/g, "-")
    .replace(/[^a-z0-9-]/g, "");
}

// Visual tokens for each achievement id, shared between the Profile badge
// grid (routes/profile.tsx) and the Weekly Learning Recap — one definition,
// so the same achievement always looks the same everywhere it appears.
export const BADGE_SVG: Record<string, string> = {
  first_step: "/public/badges/first-step.png",
  week_warrior: "/public/badges/week-warrior.png",
  month_champion: "/public/badges/month-champion.png",
  quiz_master: "/public/badges/quiz-master.png",
  half_way: "/public/badges/half-way-there.png",
  course_complete: "/public/badges/course-complete.png",
  early_bird: "/public/badges/early-bird.png",
  dedicated_learner: "/public/badges/dedicated-learner.png",
};

export const BADGE_GLOW: Record<string, string> = {
  first_step: "rgba(6,182,212,0.45)",
  week_warrior: "rgba(217,119,6,0.45)",
  month_champion: "rgba(168,85,247,0.45)",
  quiz_master: "rgba(6,182,212,0.45)",
  half_way: "rgba(234,179,8,0.45)",
  course_complete: "rgba(16,185,129,0.45)",
  early_bird: "rgba(245,158,11,0.45)",
  dedicated_learner: "rgba(59,130,246,0.45)",
};

export const BADGE_RING: Record<string, string> = {
  first_step: "#06b6d4",
  week_warrior: "#d97706",
  month_champion: "#a855f7",
  quiz_master: "#22d3ee",
  half_way: "#eab308",
  course_complete: "#10b981",
  early_bird: "#f59e0b",
  dedicated_learner: "#3b82f6",
};

// The Weekly Recap API intentionally returns bare achievement ids only (no
// name/description — see backend progress/weekly_recap_store.py), so the
// display name for the ids it can return lives here, copied from the same
// badge names shown on the Profile page rather than invented separately.
export const ACHIEVEMENT_NAMES: Record<string, string> = {
  first_step: "First Step",
  week_warrior: "Week Warrior",
  month_champion: "Month Champion",
  early_bird: "Early Bird",
};

export function achievementName(id: string): string {
  return ACHIEVEMENT_NAMES[id] ?? id;
}

export function BadgeSvgIcon({
  id,
  name,
  className = "w-20 h-20",
}: {
  id: string;
  name: string;
  className?: string;
}) {
  const [failed, setFailed] = useState(false);
  const src = BADGE_SVG[id];

  if (!src || failed) {
    return <span className="text-4xl select-none">🏅</span>;
  }

  return (
    <img
      src={src}
      alt={name}
      className={`${className} object-contain drop-shadow-lg`}
      onError={() => setFailed(true)}
    />
  );
}
