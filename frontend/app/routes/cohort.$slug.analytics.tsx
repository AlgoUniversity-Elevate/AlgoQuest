import { useEffect, useState } from "react";
import { useParams } from "react-router";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const AUTH_TOKEN_KEY = "auth_token";

interface FunnelItem {
  lesson_id: number;
  lesson_title: string;
  module_title: string;
  started: number;
  completed: number;
  drop_off_count: number;
  drop_off_rate: number;
  avg_time_seconds: number;
}

interface McqDifficultyItem {
  lesson_id: number;
  lesson_title: string;
  module_title: string;
  attempts: number;
  miss_rate: number;
}

interface HeatmapItem {
  date: string;
  active_learners: number;
  lessons_completed: number;
  minutes_spent: number;
}

interface AnalyticsPayload {
  cohort: string;
  days: number;
  top_dropoff_lessons: FunnelItem[];
  completion_funnel: FunnelItem[];
  mcq_difficulty: McqDifficultyItem[];
  engagement_heatmap: HeatmapItem[];
}

function getAuthHeaders(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export default function CohortAnalyticsPage() {
  const { slug } = useParams();
  const [data, setData] = useState<AnalyticsPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    fetch(`${API_BASE_URL}/api/admin/analytics/${slug}`, {
      credentials: "include",
      headers: getAuthHeaders(),
    })
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(res.status === 403 ? "Instructor/admin access required." : `Failed to load analytics (${res.status})`);
        }
        return res.json() as Promise<AnalyticsPayload>;
      })
      .then(setData)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [slug]);

  const handleExportCsv = async () => {
    if (!slug) return;
    const res = await fetch(`${API_BASE_URL}/api/admin/analytics/${slug}/export`, {
      credentials: "include",
      headers: getAuthHeaders(),
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${slug}-analytics.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <div className="p-8 text-sm text-gray-500">Loading instructor analytics…</div>;
  if (error) return <div className="p-8 text-sm text-red-600">{error}</div>;
  if (!data) return null;

  const maxActivity = Math.max(1, ...data.engagement_heatmap.map((d) => d.active_learners));

  return (
    <div className="mx-auto max-w-6xl space-y-8 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Instructor Analytics — {data.cohort}</h1>
          <p className="text-sm text-gray-500">Last {data.days} days</p>
        </div>
        <button
          type="button"
          onClick={handleExportCsv}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          Export CSV
        </button>
      </div>

      {/* Top 5 Drop-off Lessons */}
      <section className="rounded-xl border border-gray-200 p-5">
        <h2 className="mb-4 text-lg font-semibold">Top 5 Lessons with Highest Drop-off</h2>
        {data.top_dropoff_lessons.length === 0 ? (
          <p className="text-sm text-gray-500">No lesson progress data yet.</p>
        ) : (
          <div className="space-y-3">
            {data.top_dropoff_lessons.map((item) => (
              <div key={item.lesson_id} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="font-medium">
                    {item.module_title} — {item.lesson_title}
                  </span>
                  <span className="text-red-600 font-semibold">
                    {item.drop_off_rate}% ({item.drop_off_count}/{item.started} dropped)
                  </span>
                </div>
                <div className="h-2.5 w-full rounded-full bg-gray-100">
                  <div
                    className="h-2.5 rounded-full bg-red-500"
                    style={{ width: `${Math.min(100, item.drop_off_rate)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* MCQ Miss-Rate */}
      <section className="rounded-xl border border-gray-200 p-5">
        <h2 className="mb-4 text-lg font-semibold">MCQ Difficulty (Miss Rate)</h2>
        {data.mcq_difficulty.length === 0 ? (
          <p className="text-sm text-gray-500">No quiz attempts yet.</p>
        ) : (
          <div className="space-y-3">
            {data.mcq_difficulty.map((item) => (
              <div key={item.lesson_id} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="font-medium">
                    {item.module_title} — {item.lesson_title}
                  </span>
                  <span className="text-amber-700">
                    {item.miss_rate}% miss rate ({item.attempts} attempts)
                  </span>
                </div>
                <div className="h-2.5 w-full rounded-full bg-gray-100">
                  <div
                    className="h-2.5 rounded-full bg-amber-500"
                    style={{ width: `${Math.min(100, item.miss_rate)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Engagement Heatmap */}
      <section className="rounded-xl border border-gray-200 p-5">
        <h2 className="mb-4 text-lg font-semibold">Engagement Heatmap</h2>
        {data.engagement_heatmap.length === 0 ? (
          <p className="text-sm text-gray-500">No daily activity recorded in this period.</p>
        ) : (
          <div className="flex flex-wrap gap-1.5">
            {data.engagement_heatmap.map((day) => {
              const ratio = day.active_learners / maxActivity;
              const shade =
                ratio > 0.75 ? "bg-emerald-700 text-white" :
                ratio > 0.5 ? "bg-emerald-500 text-white" :
                ratio > 0.25 ? "bg-emerald-300 text-gray-900" :
                "bg-emerald-100 text-gray-900";
              return (
                <div
                  key={day.date}
                  title={`${day.date}: ${day.active_learners} learners, ${day.lessons_completed} completed, ${day.minutes_spent} mins`}
                  className={`flex h-9 w-9 items-center justify-center rounded text-[10px] font-medium ${shade}`}
                >
                  {day.active_learners}
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Full Completion Funnel */}
      <section className="rounded-xl border border-gray-200 p-5 overflow-x-auto">
        <h2 className="mb-4 text-lg font-semibold">Completion Funnel</h2>
        <table className="w-full text-left text-sm">
          <thead className="border-b text-gray-500">
            <tr>
              <th className="py-2 pr-4">Module</th>
              <th className="py-2 pr-4">Lesson</th>
              <th className="py-2 pr-4">Started</th>
              <th className="py-2 pr-4">Completed</th>
              <th className="py-2 pr-4">Drop-off %</th>
              <th className="py-2">Avg Time (s)</th>
            </tr>
          </thead>
          <tbody>
            {data.completion_funnel.map((row) => (
              <tr key={row.lesson_id} className="border-b last:border-0">
                <td className="py-2 pr-4">{row.module_title}</td>
                <td className="py-2 pr-4 font-medium">{row.lesson_title}</td>
                <td className="py-2 pr-4">{row.started}</td>
                <td className="py-2 pr-4">{row.completed}</td>
                <td className="py-2 pr-4">{row.drop_off_rate}%</td>
                <td className="py-2">{row.avg_time_seconds}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
