// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

export interface CohortHealth {
  cohort_id: number;
  cohort_name: string;
  total_learners: number;
  completed_learners: number;
  completion_rate: number;
}

export interface BusinessAnalytics {
  overview: {
    total_enrollments: number;
    unique_learners: number;
    completed_enrollments: number;
    completion_rate: number;
  };
  activity: {
    count: number;
    start_date: string;
    end_date: string;
    scope: string;
  };
  cohort_health: CohortHealth[];
  cohorts: {
    id: number;
    name: string;
  }[];
  enrollment_trends: {
    date: string;
    enrollments: number;
  }[];
  revenue: {
    available: boolean;
    collections: number | null;
    mrr: number | null;
    refund_rate: number | null;
    reason?: string;
  };
  funnel: {
    available: boolean;
    visits: number | null;
    signups: number | null;
    checkout: number | null;
    paid: number | null;
    reason?: string;
  };
}

export interface AnalyticsFilters {
  cohort_id: string;
  start_date: string;
  end_date: string;
}

export async function fetchBusinessAnalytics(
  filters: AnalyticsFilters,
  signal?: AbortSignal,
): Promise<BusinessAnalytics> {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value) {
      params.set(key, value);
    }
  });

  const response = await fetch(
    `/api/analytics/business?${params.toString()}`,
    {
      method: "GET",
      credentials: "include",
      headers: {
        Accept: "application/json",
      },
      signal,
    },
  );

  if (response.status === 401 || response.status === 403) {
    throw new Error(
      "Staff access required. Sign in through Django admin.",
    );
  }

  if (response.status === 400) {
    throw new Error("Please check your selected filters.");
  }

  if (!response.ok) {
    throw new Error("Unable to load analytics.");
  }

  const contentType = response.headers.get("content-type");

  if (!contentType?.includes("application/json")) {
    throw new Error(
      "The analytics API is unavailable. Check the API proxy.",
    );
  }

  return response.json();
}
