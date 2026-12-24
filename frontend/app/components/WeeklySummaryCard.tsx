// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { Card, CardContent } from "~/components/ui";
import { api } from "~/lib/api";

type Summary = Awaited<ReturnType<typeof api.getWeeklyLearningSummary>>;

export function WeeklySummaryCard() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api
      .getWeeklyLearningSummary()
      .then(setSummary)
      .catch(() => setFailed(true));
  }, []);

  if (failed) {
    return <p className="mb-8 text-sm text-muted">Weekly summary is unavailable right now.</p>;
  }
  if (!summary) return null;

  const stats = [
    { label: "Lessons completed", value: summary.lessonsCompleted },
    { label: "Quiz attempts", value: summary.quizzesAttempted },
    { label: "Day streak", value: summary.currentStreak },
  ];

  return (
    <Card className="mb-8">
      <CardContent>
        <h2 className="text-lg font-semibold">This week</h2>
        <p className="text-sm text-muted">
          {summary.lessonsCompleted > 0
            ? "Nice work, keep the momentum going!"
            : "Complete a lesson to get your week started."}
        </p>
        <div className="mt-4 grid grid-cols-3 gap-4">
          {stats.map((s) => (
            <div key={s.label}>
              <p className="text-2xl font-bold">{s.value}</p>
              <p className="text-sm text-muted">{s.label}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-sm text-muted">
          Lessons completed last week: {summary.lastWeekLessonsCompleted}
        </p>
        {summary.achievements.length > 0 && (
          <p className="mt-2 text-sm">Achievements: {summary.achievements.join(", ")}</p>
        )}
        <button
          type="button"
          className="mt-3 text-sm font-medium underline"
          onClick={() =>
            navigator.clipboard.writeText(
              `My week: ${summary.lessonsCompleted} lessons, ${summary.quizzesAttempted} quiz attempts, ${summary.currentStreak} day streak.`,
            )
          }
        >
          Copy summary
        </button>
      </CardContent>
    </Card>
  );
}
