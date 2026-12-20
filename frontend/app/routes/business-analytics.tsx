// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

import { useEffect, useState } from "react";

import {
  fetchBusinessAnalytics,
  type AnalyticsFilters,
  type BusinessAnalytics,
} from "~/lib/business-analytics";

const initialFilters: AnalyticsFilters = {
  cohort_id: "",
  start_date: "",
  end_date: "",
};

function MetricCard({
  title,
  value,
  description,
}: {
  title: string;
  value: string | number;
  description: string;
}) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <p className="text-sm font-medium text-slate-500">
        {title}
      </p>

      <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </p>

      <p className="mt-3 text-xs text-slate-500">
        {description}
      </p>
    </article>
  );
}

function currency(value: number | null) {
  if (value === null) {
    return "Unavailable";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
  }).format(value);
}

export default function BusinessAnalyticsPage() {
  const [data, setData] = useState<BusinessAnalytics | null>(null);
  const [filters, setFilters] =
    useState<AnalyticsFilters>(initialFilters);

  const [draft, setDraft] =
    useState<AnalyticsFilters>(initialFilters);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    setLoading(true);
    setError("");
    setData(null);

    fetchBusinessAnalytics(filters, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setData(result);
        }
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load analytics.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [filters, refresh]);

  const maxEnrollments = Math.max(
    1,
    ...(data?.enrollment_trends.map(
      (item) => item.enrollments,
    ) ?? []),
  );

  const funnelStages = data
    ? [
        { name: "Visits", value: data.funnel.visits },
        { name: "Signups", value: data.funnel.signups },
        { name: "Checkout", value: data.funnel.checkout },
        { name: "Paid", value: data.funnel.paid },
      ]
    : [];

  const inputStyle =
    "rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900";

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8 text-slate-900 md:px-10">
      <div className="mx-auto max-w-7xl space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="mb-2 text-xs font-bold uppercase tracking-widest text-indigo-600">
              AlgoQuest / Analytics
            </p>

            <h1 className="text-3xl font-bold tracking-tight">
              Business Dashboard
            </h1>

            <p className="mt-2 text-sm text-slate-500">
              Monitor learner engagement, enrollment and business performance.
            </p>
          </div>

          <button
            type="button"
            onClick={() => setRefresh((value) => value + 1)}
            className="rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Refresh data
          </button>
        </header>

        <form
          onSubmit={(event) => {
            event.preventDefault();

            if (
              draft.start_date &&
              draft.end_date &&
              draft.start_date > draft.end_date
            ) {
              setError("Start date must be before the end date.");
              return;
            }

            setFilters({ ...draft });
          }}
          className="flex flex-wrap items-end gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
        >
          <label className="flex flex-col gap-2 text-sm font-medium">
            Cohort

            <select
              value={draft.cohort_id}
              className={inputStyle}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  cohort_id: event.target.value,
                })
              }
            >
              <option value="">All cohorts</option>

              {data?.cohorts.map((cohort) => (
                <option key={cohort.id} value={cohort.id}>
                  {cohort.name}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-2 text-sm font-medium">
            Start date

            <input
              type="date"
              className={inputStyle}
              value={draft.start_date}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  start_date: event.target.value,
                })
              }
            />
          </label>

          <label className="flex flex-col gap-2 text-sm font-medium">
            End date

            <input
              type="date"
              className={inputStyle}
              value={draft.end_date}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  end_date: event.target.value,
                })
              }
            />
          </label>

          <button
            type="submit"
            className="rounded-lg bg-slate-900 px-5 py-2 text-sm font-medium text-white hover:bg-slate-700"
          >
            Apply filters
          </button>

          <button
            type="button"
            onClick={() => {
              setDraft(initialFilters);
              setFilters({ ...initialFilters });
            }}
            className="rounded-lg border border-slate-300 px-5 py-2 text-sm font-medium hover:bg-slate-100"
          >
            Reset
          </button>
        </form>

        {loading && (
          <div
            role="status"
            className="rounded-2xl bg-white p-12 text-center text-slate-500"
          >
            Loading business analytics…
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-700"
          >
            {error}
          </div>
        )}

        {data && !loading && !error && (
          <>
            <section>
              <h2 className="mb-4 text-xl font-semibold">
                Learner overview
              </h2>

              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <MetricCard
                  title="Total enrollments"
                  value={data.overview.total_enrollments}
                  description="Active and completed enrollments"
                />

                <MetricCard
                  title="Unique learners"
                  value={data.overview.unique_learners}
                  description="Distinct enrolled students"
                />

                <MetricCard
                  title="Active learners"
                  value={data.activity.count}
                  description={`${data.activity.start_date} to ${data.activity.end_date}`}
                />

                <MetricCard
                  title="Completion rate"
                  value={`${data.overview.completion_rate}%`}
                  description="Based on completed enrollment status"
                />
              </div>

              <p className="mt-3 text-xs text-slate-500">
                Enrollment metrics use enrollment dates. Activity counts
                learners with updated lesson progress across the platform.
              </p>
            </section>

            <section>
              <h2 className="mb-4 text-xl font-semibold">
                Revenue overview
              </h2>

              <div className="grid gap-4 md:grid-cols-3">
                <MetricCard
                  title="Total collections"
                  value={currency(data.revenue.collections)}
                  description="Verified payments"
                />

                <MetricCard
                  title="Monthly recurring revenue"
                  value={currency(data.revenue.mrr)}
                  description="Recurring subscriptions"
                />

                <MetricCard
                  title="Refund rate"
                  value={
                    data.revenue.refund_rate === null
                      ? "Unavailable"
                      : `${data.revenue.refund_rate}%`
                  }
                  description="Refunded payments"
                />
              </div>

              {!data.revenue.available && (
                <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
                  {data.revenue.reason}
                </p>
              )}
            </section>

            <section className="grid gap-6 lg:grid-cols-2">
              <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="text-xl font-semibold">
                  Enrollment trends
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Daily enrollments in the selected period
                </p>

                {data.enrollment_trends.length === 0 ? (
                  <p className="py-12 text-center text-sm text-slate-500">
                    No enrollment data available.
                  </p>
                ) : (
                  <div className="mt-6 flex h-64 items-end gap-3 overflow-x-auto pb-2">
                    {data.enrollment_trends.map((item) => (
                      <div
                        key={item.date}
                        className="flex h-full min-w-16 flex-1 flex-col items-center justify-end gap-2"
                      >
                        <span className="text-xs font-semibold">
                          {item.enrollments}
                        </span>

                        <div
                          className="w-8 rounded-t-lg bg-indigo-500 transition-all hover:bg-indigo-700"
                          style={{
                            height: `${(item.enrollments / maxEnrollments) * 75}%`,
                          }}
                          title={`${item.date}: ${item.enrollments} enrollments`}
                        />

                        <span className="text-xs text-slate-500">
                          {item.date.slice(5)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </article>

              <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="text-xl font-semibold">
                  Conversion funnel
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Visitor journey from first visit to payment
                </p>

                <div className="mt-6 space-y-5">
                  {funnelStages.map((stage) => (
                    <div key={stage.name}>
                      <div className="mb-2 flex justify-between text-sm">
                        <span>{stage.name}</span>

                        <strong>
                          {stage.value ?? "Unavailable"}
                        </strong>
                      </div>

                      <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                        {stage.value !== null &&
                          data.funnel.visits !== null &&
                          data.funnel.visits > 0 && (
                            <div
                              className="h-full rounded-full bg-indigo-500"
                              style={{
                                width: `${Math.min(
                                  100,
                                  (stage.value / data.funnel.visits) * 100,
                                )}%`,
                              }}
                            />
                          )}
                      </div>
                    </div>
                  ))}
                </div>

                {!data.funnel.available && (
                  <p className="mt-6 text-sm text-amber-700">
                    {data.funnel.reason}
                  </p>
                )}
              </article>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-xl font-semibold">
                Cohort health
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Compare enrollment and completion across cohorts.
              </p>

              <div className="mt-6 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="p-4">Cohort</th>
                      <th className="p-4">Learners</th>
                      <th className="p-4">Completed</th>
                      <th className="p-4">Completion rate</th>
                    </tr>
                  </thead>

                  <tbody>
                    {data.cohort_health.map((cohort) => (
                      <tr
                        key={cohort.cohort_id}
                        className="border-t border-slate-100 hover:bg-slate-50"
                      >
                        <td className="p-4 font-medium">
                          {cohort.cohort_name}
                        </td>

                        <td className="p-4">
                          {cohort.total_learners}
                        </td>

                        <td className="p-4">
                          {cohort.completed_learners}
                        </td>

                        <td className="min-w-48 p-4">
                          <div className="flex items-center gap-3">
                            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                              <div
                                className="h-full rounded-full bg-emerald-500"
                                style={{
                                  width: `${cohort.completion_rate}%`,
                                }}
                              />
                            </div>

                            <span className="font-medium">
                              {cohort.completion_rate}%
                            </span>
                          </div>
                        </td>
                      </tr>
                    ))}

                    {data.cohort_health.length === 0 && (
                      <tr>
                        <td
                          colSpan={4}
                          className="p-10 text-center text-slate-500"
                        >
                          No matching enrollments found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </div>
    </main>
  );
}
