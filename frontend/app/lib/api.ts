// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
/**
 * API Client for the Cohort App
 *
 * This module provides a centralized API client that abstracts all data fetching.
 * All data is fetched from the Django backend.
 */

import { AnalyticsEvent, apiHeaders, track } from "~/lib/analytics";

// Configuration - Django backend URL
// In production, this should be empty string (same domain) or the full URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

// Cohort interface - matches backend Cohort model
export interface Cohort {
  id: string;
  name: string;
  slug: string;
  description: string;
  longDescription: string;
  icon: string;
  color: string;
  image: string;
  heroVideoUrl?: string;
  duration: string;
  level: "Beginner" | "Intermediate" | "Advanced";
  enrolledCount: number;
  startDate: string;
  price: number;
  originalPrice: number;
  features: string[];
  curriculum: {
    title: string;
    topics: string[];
  }[];
  // Per-cohort content (optional - may come from API or use defaults)
  mentors?: Instructor[];
  testimonials?: Testimonial[];
  faqs?: FAQ[];
  painPoints?: PainPoint[];
  transformations?: Transformation[];
  achievements?: Achievement[];
  whyDifferentCards?: WhyDifferentCard[];
  whyDifferent?: WhyDifferentConfig;
  programOverview?: ProgramOverviewConfig;
  mentorInsights?: MentorInsight[];
  mentorInsightsConfig?: MentorInsightsConfig;
  hasKnowledgeBase?: boolean;
  knowledgeBaseTitle?: string;
  knowledgeBaseDescription?: string;
}

export interface PainPoint {
  iconName: string;
  title: string;
  description: string;
}

export interface Transformation {
  before: string;
  after: string;
}

export interface Achievement {
  badgeText: string;
  title: string;
  subtitle: string;
  description: string;
  highlights: { icon: string; text: string }[];
  videoUrl?: string;
  videoThumbnail?: string;
}

interface PricingPlan {
  id: string;
  name: string;
  badge: string;
  originalPrice?: number;
  price?: number;
  pricePerMonth?: number;
  gstRate: number;
  total: number;
  description: string;
  highlight: boolean;
}

interface CohortsResponse {
  cohorts: Cohort[];
}

interface CohortResponse {
  cohort: Cohort;
  pricingPlans: PricingPlan[];
}

// Auth types
export interface User {
  id: string;
  email: string;
  name: string;
  phone?: string;
  avatar?: string;
}

export interface AuthResponse {
  user: User;
  token: string;
}

export interface AuthError {
  error: string;
}

/**
 * Thrown by apiFetch on any non-OK response. Carries the structured error body
 * (code, support_email, transfer_ticket, etc.) instead of collapsing everything
 * to a plain message, so callers like LoginForm can branch on `code`.
 */
export class ApiError extends Error {
  status: number;
  code?: string;
  data: Record<string, unknown>;

  constructor(message: string, status: number, data: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
    this.code = typeof data.code === "string" ? data.code : undefined;
  }
}

// Enrollment types
export interface Enrollment {
  id: string;
  userId: string;
  cohortId: string;
  cohortSlug: string;
  amount: number;
  status: "pending" | "active" | "completed" | "refunded";
  enrolledAt: string;
  expiresAt?: string;
}

export interface EnrollmentsResponse {
  enrollments: Enrollment[];
}

export interface EnrollmentCheckResponse {
  enrolled: boolean;
  authenticated: boolean;
  enrollment?: Enrollment;
}

export interface BatchEnrollment {
  id: number;
  name: string;
  cohort: {
    id: string;
    name: string;
    slug: string;
  };
  startDate: string | null;
  endDate: string | null;
  isActive: boolean;
  enrolledAt: string;
}

// Landing Page Content Types
export interface HeroConfig {
  headline: string;
  subheadline: string;
  videoUrl: string;
  posterUrl?: string;
  ctaText: string;
  ctaHref: string;
  urgencyText: string;
  stats: Array<{ value: string; label: string }>;
}

export interface CountdownConfig {
  enrollmentDeadline: string;
  seatsLeft: number;
  cohortName: string;
  cohortStartDate: string;
}

export interface SocialProofStats {
  totalEnrolled: number;
  completionRate: number;
  companiesHiring: number;
  averageRating: number;
}

export interface CompanyLogo {
  name: string;
  logo: string;
}

export interface Instructor {
  name: string;
  role: string;
  bio: string;
  image: string;
  achievementBadges: { icon: string; text: string }[];
  experienceLogos: { name: string; url: string }[];
  linkedinUrl?: string;
}

export interface Testimonial {
  id: number;
  name: string;
  role: string;
  company: string;
  previousRole?: string;
  image: string;
  content: string;
  rating: number;
  salaryBefore?: string;
  salaryAfter?: string;
  videoUrl?: string;
  linkedinUrl?: string;
  featured?: boolean;
  type?: "text" | "salary" | "video";
}

export interface SalaryReveal {
  name: string;
  image: string;
  previousCompany: string;
  currentCompany: string;
  salaryBefore: string;
  salaryAfter: string;
  percentIncrease: number;
  timeline: string;
}

export interface Bonus {
  title: string;
  description: string;
  value: string;
  features: string[];
  iconName: string;
}

export interface FAQ {
  question: string;
  answer: string;
}

export interface GuaranteeConfig {
  days: number;
}

export interface ContactConfig {
  email: string;
  phone: string;
  footerTagline: string;
}

export interface WhyDifferentConfig {
  videoUrl: string;
  videoThumbnail?: string;
  presenterName?: string;
  presenterTitle?: string;
}

export interface WhyDifferentCard {
  iconName: string;
  title: string;
  description: string;
}

export interface ProgramOverviewConfig {
  videoUrl: string;
  title?: string;
  subtitle?: string;
}

export interface MentorInsight {
  id: number;
  title: string;
  category: string;
  description: string;
  videoUrl: string;
  thumbnail: string;
}

export interface MentorInsightsConfig {
  headline: string;
  subtitle?: string;
}

export interface LandingPageContent {
  hero: HeroConfig | null;
  countdown: CountdownConfig | null;
  stats: SocialProofStats | null;
  contact: ContactConfig | null;
  whyDifferent?: WhyDifferentConfig | null;
  whyDifferentCards?: WhyDifferentCard[];
  transformations?: Transformation[];
  companies: CompanyLogo[];
  instructors: Instructor[];
  testimonials: Testimonial[];
  salaryReveals: SalaryReveal[];
  bonuses: Bonus[];
  faqs: FAQ[];
  guarantee: GuaranteeConfig | null;
}

const AUTH_TOKEN_KEY = "auth_token";

// The CTF arena is a separate service. In production nginx routes /api/ctf/ to
// it on the API's own domain, so the URL only differs in development.
const CTF_API_URL =
  import.meta.env.VITE_CTF_API_URL || (import.meta.env.DEV ? "http://localhost:8001" : API_BASE_URL);

// De-dupes concurrent refresh attempts so multiple simultaneous 401s only
// trigger one /api/auth/refresh call.
let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = apiFetch<{ token: string }>("/api/auth/refresh", { method: "POST" })
      .then((r) => {
        if (typeof window !== "undefined") localStorage.setItem(AUTH_TOKEN_KEY, r.token);
        return r.token;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

/**
 * Fetch wrapper with error handling, credentialed cookies (needed for the
 * device-bound refresh-token cookie), and a one-shot silent-refresh retry on 401.
 */
async function apiFetch<T>(endpoint: string, options?: RequestInit, _retried = false): Promise<T> {
  // Retrieve token from localStorage if available
  let authHeader = {};
  if (typeof window !== "undefined") {
    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (token) {
      authHeader = { Authorization: `Bearer ${token}` };
    }
  }

  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...apiHeaders(),
      ...authHeader,
      ...options?.headers,
    },
  });

  if (response.status === 401 && !_retried && !endpoint.startsWith("/api/auth/")) {
    try {
      const newToken = await refreshAccessToken();
      return apiFetch<T>(
        endpoint,
        { ...options, headers: { ...options?.headers, Authorization: `Bearer ${newToken}` } },
        true,
      );
    } catch {
      if (typeof window !== "undefined") {
        localStorage.removeItem(AUTH_TOKEN_KEY);
        window.dispatchEvent(new CustomEvent("auth:logout"));
      }
      // Fall through to the original 401 below.
    }
  }

  if (!response.ok) {

    if (response.status >= 500 || response.status === 429) {
      track(AnalyticsEvent.API_ERROR, { endpoint: endpoint.split("?")[0], status: response.status, method: options?.method ?? "GET" });
    }
    const data = await response.json().catch(() => ({ error: "Request failed" }));
    throw new ApiError(data.error || `HTTP ${response.status}`, response.status, data);
  }

  if (response.status === 204 || response.headers.get("content-length") === "0") {
    return undefined as T;
  }

  return response.json();
}

// Short-lived token for the CTF service, tied to the session that requested it.
let ctfToken: { value: string; session: string; expiresAt: number } | null = null;

async function getCtfToken(): Promise<string | null> {
  const session = typeof window !== "undefined" ? localStorage.getItem(AUTH_TOKEN_KEY) : null;
  if (!session) {
    ctfToken = null;
    return null;
  }
  if (ctfToken && ctfToken.session === session && Date.now() < ctfToken.expiresAt) return ctfToken.value;
  try {
    // Goes through apiFetch, so an expired AlgoQuest session is refreshed first.
    const r = await apiFetch<{ token: string; expires_in: number }>("/api/ctf-token", { method: "POST" });
    ctfToken = {
      value: r.token,
      session: localStorage.getItem(AUTH_TOKEN_KEY) ?? session,
      expiresAt: Date.now() + (r.expires_in - 30) * 1000,
    };
    return r.token;
  } catch {
    return null; // public CTF pages still work signed out
  }
}

/** fetch against the CTF service, retrying once with a fresh token on 401. */
async function ctfRequest(endpoint: string, options?: RequestInit, _retried = false): Promise<Response> {
  const token = await getCtfToken();
  const response = await fetch(`${CTF_API_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...apiHeaders(),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });
  if (response.status === 401 && token && !_retried) {
    ctfToken = null;
    return ctfRequest(endpoint, options, true);
  }
  return response;
}

async function ctfFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await ctfRequest(endpoint, options);
  if (!response.ok) {
    if (response.status >= 500 || response.status === 429) {
      track(AnalyticsEvent.API_ERROR, { endpoint, status: response.status, method: options?.method ?? "GET" });
    }
    const data = await response.json().catch(() => ({ error: "Request failed" }));
    throw new ApiError(data.error || data.detail || `HTTP ${response.status}`, response.status, data);
  }
  return response.json();
}

/**
 * API Methods
 */
export const api = {
  /**
   * Fetch all cohorts
   */
  async getCohorts(): Promise<CohortsResponse> {
    return apiFetch<CohortsResponse>("/api/cohorts");
  },

  /**
   * Fetch landing page content (hero, testimonials, FAQs, etc.)
   */
  async getLandingPageContent(): Promise<LandingPageContent> {
    return apiFetch<LandingPageContent>("/api/content/landing");
  },

  /**
   * Fetch a single cohort by slug
   */
  async getCohortBySlug(slug: string): Promise<CohortResponse> {
    return apiFetch<CohortResponse>(`/api/cohorts/${slug}`);
  },

  // Auth methods

  /**
   * Login with email and password
   */
  async login(
    email: string,
    password: string,
    deviceUuid: string,
    fingerprintHash: string,
  ): Promise<AuthResponse> {
    return apiFetch<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password, device_uuid: deviceUuid, fingerprint_hash: fingerprintHash }),
    });
  },

  /**
   * Sign up with name, email, phone, and password
   */
  async signup(
    name: string,
    email: string,
    phone: string,
    password: string,
    deviceUuid: string,
    fingerprintHash: string,
  ): Promise<AuthResponse> {
    return apiFetch<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({
        name, email, phone, password, device_uuid: deviceUuid, fingerprint_hash: fingerprintHash,
      }),
    });
  },

  /**
   * Mint a new access token from the HttpOnly device refresh-token cookie.
   */
  async refreshToken(): Promise<{ token: string }> {
    return apiFetch<{ token: string }>("/api/auth/refresh", { method: "POST" });
  },

  /**
   * Submit a Device Transfer Request after a DEVICE_MISMATCH login error.
   * Authenticated via the signed transfer_ticket from that error, not a Bearer token.
   */
  async submitDeviceTransferRequest(data: {
    transferTicket: string;
    reason: string;
    deviceUuid: string;
    fingerprintHash: string;
  }): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/devices/transfer-requests", {
      method: "POST",
      body: JSON.stringify({
        transfer_ticket: data.transferTicket,
        reason: data.reason,
        device_uuid: data.deviceUuid,
        fingerprint_hash: data.fingerprintHash,
      }),
    });
  },

  /**
   * Logout the current user
   */
  async logout(): Promise<{ success: boolean }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    return apiFetch<{ success: boolean }>("/api/auth/logout", {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  },

  /**
   * Get current authenticated user
   */
  async getCurrentUser(): Promise<{ user: User }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) {
      throw new Error("Not authenticated");
    }
    return apiFetch<{ user: User }>("/api/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  // Enrollment methods

  /**
   * Get current user's enrollments
   */
  async getEnrollments(): Promise<EnrollmentsResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) {
      throw new Error("Not authenticated");
    }
    return apiFetch<EnrollmentsResponse>("/api/enrollments", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Check if user is enrolled in a cohort
   */
  async checkEnrollment(cohortId: string): Promise<EnrollmentCheckResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    return apiFetch<EnrollmentCheckResponse>(
      `/api/enrollments/check?cohortId=${encodeURIComponent(cohortId)}`,
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
  },

  /**
   * Get current user's batch enrollments
   */
  async getMyBatches(): Promise<BatchEnrollment[]> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) {
      throw new Error("Not authenticated");
    }
    return apiFetch<BatchEnrollment[]>("/api/batches/my", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Create a new enrollment
   */
  async createEnrollment(data: {
    cohortId: string;
    cohortSlug: string;
  }): Promise<{ enrollment: Enrollment }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) {
      throw new Error("Not authenticated");
    }
    return apiFetch<{ enrollment: Enrollment }>("/api/enrollments", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    });
  },


  async getCurriculum(cohortSlug: string): Promise<CurriculumResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    return apiFetch<CurriculumResponse>(`/api/curriculum/${cohortSlug}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  },


  async getLesson(cohortSlug: string, lessonId: number): Promise<{ lesson: CurriculumLesson }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    return apiFetch<{ lesson: CurriculumLesson }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  },


  async forgotPassword(email: string): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  async resetPassword(token: string, password: string): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, password }),
    });
  },

  async requestPasswordResetOtp(email: string): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/auth/password-reset/request", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  async verifyPasswordResetOtp(email: string, otp: string): Promise<{ reset_token: string }> {
    return apiFetch<{ reset_token: string }>("/api/auth/password-reset/verify-otp", {
      method: "POST",
      body: JSON.stringify({ email, otp }),
    });
  },

  async setNewPassword(resetToken: string, password: string, confirmPassword: string): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/auth/password-reset/set-password", {
      method: "POST",
      body: JSON.stringify({ reset_token: resetToken, password, confirm_password: confirmPassword }),
    });
  },

   /**
   * Request a login OTP be sent to an existing account's email
   */
  async requestLoginOtp(email: string): Promise<{ message: string }> {
    return apiFetch<{ message: string }>("/api/auth/otp/request", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  /**
   * Verify a login OTP and sign in
   */
  async verifyLoginOtp(
    email: string,
    otp: string,
    deviceUuid: string,
    fingerprintHash: string,
  ): Promise<AuthResponse> {
    return apiFetch<AuthResponse>("/api/auth/otp/verify", {
      method: "POST",
      body: JSON.stringify({
        email, otp, device_uuid: deviceUuid, fingerprint_hash: fingerprintHash,
      }),
    });
  },

  async submitMCQ(
    _cohortSlug: string,
    lessonId: number,
    _mcqId: number,
    selectedAnswer: number,
    correctAnswer: number,
    totalQuestions: number,

  ): Promise<{ correct: boolean; correctAnswer: number; explanation: string }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");

    const correct = selectedAnswer === correctAnswer;
    const score = correct ? 1 : 0;
    // Record the attempt so quiz_master badge can be tracked
    await apiFetch(`/api/progress/lesson/${lessonId}/mcq`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ score, total: 1 }),
    }).catch(() => {
      // Non-blocking — badge tracking failure shouldn't break the MCQ UX
    });
    return {
      correct,
      correctAnswer,
      explanation: "",
    };
  },

  async submitLessonMCQScore(
    _cohortSlug: string,
    lessonId: number,
    score: number,
    total: number,
  ): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    await apiFetch(`/api/progress/lesson/${lessonId}/mcq`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ score, total }),
    });
  },

  async getLessonMCQAttempt(
    _cohortSlug: string,
    lessonId: number,
  ): Promise<{ score: number; total: number; attemptedAt: string } | null> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) return null;
    try {
      return await apiFetch<{ score: number; total: number; attemptedAt: string }>(
        `/api/progress/lesson/${lessonId}/mcq`,
        { headers: { Authorization: `Bearer ${token}` } },
      );
    } catch {
      // Endpoint not yet implemented on backend — fail silently
      return null;
    }
  },

  async fetchProfile(): Promise<ProfileData> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<ProfileData>("/api/profile", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async getContinueLearning(
    cohortSlug: string,
  ): Promise<{ nextLessonId: number | null; progressPercent: number }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch(`/api/progress/${cohortSlug}/continue-learning`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async updateProfile(data: Partial<{
    name: string;
    phone: string;
    bio: string;
    linkedinUrl: string;
    githubUrl: string;
    location: string;
    websiteUrl: string;
  }>): Promise<{ user: ProfileUser }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ user: ProfileUser }>("/api/profile", {
      method: "PATCH",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    });
  },

  async updateLessonCompletion(
  lessonId: number,
  completed: boolean
) {
  const token =
    typeof window !== "undefined"
      ? localStorage.getItem("auth_token")
      : null;

  if (!token) {
    throw new Error("Not authenticated");
  }

  return apiFetch(
    `/api/progress/lesson/${lessonId}/complete`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        completed,
      }),
    }
  );
},

  async getCalendarEvents(cohortSlug: string): Promise<CalendarEventsResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<CalendarEventsResponse>(`/api/curriculum/${cohortSlug}/calendar`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async getKnowledgeBase(cohortSlug: string): Promise<KnowledgeBaseResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<KnowledgeBaseResponse>(`/api/knowledge-base/${cohortSlug}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async logSecurityEvent(data: {
    event_type: string;
    lesson_id?: number;
    cohort_slug?: string;
    metadata?: Record<string, unknown>;
  }): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) return;
    await apiFetch<{ logged: boolean }>("/api/security/log", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    });
  },

  // ── Showcase ──────────────────────────────────────────────────────────────

  async getShowcaseProjects(cohortSlug?: string): Promise<{ projects: ShowcaseProject[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    const query = cohortSlug ? `?cohort=${cohortSlug}` : "";
    return apiFetch<{ projects: ShowcaseProject[] }>(`/api/showcase/${query}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  },

  async getShowcaseProject(id: number): Promise<{ project: ShowcaseProject }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    return apiFetch<{ project: ShowcaseProject }>(`/api/showcase/${id}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  },

  async submitShowcaseProject(data: ShowcaseSubmitData): Promise<{ message: string; id: number }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ message: string; id: number }>("/api/showcase/submit", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    });
  },

  async getMyShowcaseSubmission(): Promise<{ submission: MyShowcaseSubmission | null }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ submission: MyShowcaseSubmission | null }>("/api/showcase/my-submission", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async addShowcaseFeedback(projectId: number, content: string): Promise<{ feedback: ShowcaseFeedback }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ feedback: ShowcaseFeedback }>(`/api/showcase/${projectId}/feedback`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content }),
    });
  },
  // ── CTF ───────────────────────────────────────────────────────────────────

  async getCtfEvents(): Promise<{ events: CtfEvent[] }> {
    return ctfFetch<{ events: CtfEvent[] }>("/api/ctf/events");
  },

  async getCtfEvent(slug: string): Promise<CtfEventDetail> {
    return ctfFetch<CtfEventDetail>(`/api/ctf/events/${slug}`);
  },

  async registerCtf(
    slug: string,
    body: { action: "solo" } | { action: "create"; name: string } | { action: "join"; invite_code: string },
  ): Promise<{ my_team: CtfTeam }> {
    return ctfFetch(`/api/ctf/events/${slug}/register`, { method: "POST", body: JSON.stringify(body) });
  },

  async leaveCtf(slug: string): Promise<{ left: boolean }> {
    return ctfFetch(`/api/ctf/events/${slug}/leave`, { method: "POST" });
  },

  async getCtfChallenges(slug: string): Promise<{ challenges: CtfChallengeSummary[]; phase: CtfPhase; my_team: CtfTeam | null }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges`);
  },

  async getCtfChallenge(slug: string, id: number): Promise<{ challenge: CtfChallengeDetail }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}`);
  },

  async submitCtfFlag(slug: string, id: number, flag: string): Promise<CtfSubmitResult> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/submit`, { method: "POST", body: JSON.stringify({ flag }) });
  },

  async unlockCtfHint(slug: string, id: number, hintId: number): Promise<{ hint: CtfHint }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/hints/${hintId}/unlock`, { method: "POST" });
  },

  async getCtfScoreboard(slug: string): Promise<CtfScoreboard> {
    return ctfFetch(`/api/ctf/events/${slug}/scoreboard`);
  },

  async getCtfLeaderboard(): Promise<CtfGlobalLeaderboard> {
    return ctfFetch("/api/ctf/leaderboard");
  },

  /** Download an attachment with the auth header (plain <a href> can't send the bearer token). */
  async downloadCtfFile(slug: string, challengeId: number, file: { id: number; name: string }): Promise<void> {
    const res = await ctfRequest(`/api/ctf/events/${slug}/challenges/${challengeId}/files/${file.id}`);
    if (!res.ok) throw new ApiError("Download failed", res.status);
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = file.name;
    a.click();
    URL.revokeObjectURL(url);
  },

  async getCtfInstance(slug: string, id: number): Promise<{ instance: CtfInstance | null }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/instance`);
  },

  async startCtfInstance(slug: string, id: number): Promise<{ instance: CtfInstance | null }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/instance`, { method: "POST" });
  },

  async stopCtfInstance(slug: string, id: number): Promise<{ instance: CtfInstance | null }> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/instance`, { method: "DELETE" });
  },

  async getCtfWriteups(slug: string, id: number): Promise<CtfWriteups> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/writeups`);
  },

  async saveCtfWriteup(slug: string, id: number, content: string): Promise<CtfWriteups> {
    return ctfFetch(`/api/ctf/events/${slug}/challenges/${id}/writeups`, { method: "PUT", body: JSON.stringify({ content }) });
  },

  async getCtfProgress(): Promise<CtfProgress> {
    return ctfFetch("/api/ctf/me/progress");
  },

  async getLessonChecklist(lessonId: number): Promise<LessonChecklist> {
    const token =
      typeof window !== "undefined"
        ? localStorage.getItem("auth_token")
        : null;

    if (!token) {
      throw new Error("Not authenticated");
    }

    return apiFetch<LessonChecklist>(
      `/api/progress/lesson/${lessonId}/checklist`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );
  },

  async updateLessonChecklist(
    lessonId: number,
    type: "video" | "notes" | "mcq" | "assignment",
    completed: boolean,
  ): Promise<LessonChecklist> {

    const token =
      typeof window !== "undefined"
        ? localStorage.getItem("auth_token")
        : null;

    if (!token) {
      throw new Error("Not authenticated");
    }

    return apiFetch<LessonChecklist>(
      `/api/progress/lesson/${lessonId}/checklist`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          type,
          completed,
        }),
      }
    );
  },

  async getBookmarks(): Promise<{ bookmarks: BookmarkedLesson[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ bookmarks: BookmarkedLesson[] }>("/api/progress/bookmarks", {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async toggleBookmark(lessonId: number): Promise<{ isBookmarked: boolean }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ isBookmarked: boolean }>(`/api/progress/lesson/${lessonId}/bookmark`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Fetch the leaderboard for a cohort.
   */
  async getLeaderboard(
    cohortSlug: string,
    page = 1,
    perPage = 20
  ): Promise<LeaderboardResponse> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<LeaderboardResponse>(
      `/api/cohorts/${cohortSlug}/leaderboard?page=${page}&per_page=${perPage}`,
      { headers: { Authorization: `Bearer ${token}` } }
    );
  },
  // ── Video Notes ──────────────────────────────────────────────────────────

  async getLessonNotes(cohortSlug: string, lessonId: number): Promise<{ notes: VideoNote[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ notes: VideoNote[] }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/notes`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async createLessonNote(cohortSlug: string, lessonId: number, content: string, timestamp: number): Promise<{ note: VideoNote }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ note: VideoNote }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/notes`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content, timestamp }),
    });
  },

  async deleteLessonNote(cohortSlug: string, lessonId: number, noteId: number): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    await apiFetch<void>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/notes/${noteId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async getNotesDiary(cohortSlug: string): Promise<{ notes: VideoNote[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ notes: VideoNote[] }>(`/api/curriculum/${cohortSlug}/notes`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  // ── Discussion / Lecture Thread ───────────────────────────────────────────

  async getDiscussion(cohortSlug: string, lessonId: number): Promise<{ posts: LessonPost[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ posts: LessonPost[] }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async createPost(cohortSlug: string, lessonId: number, content: string): Promise<{ post: LessonPost }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ post: LessonPost }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content }),
    });
  },

  async deletePost(cohortSlug: string, lessonId: number, postId: number): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    await apiFetch<void>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async createReply(cohortSlug: string, lessonId: number, postId: number, content: string): Promise<{ reply: LessonReply }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ reply: LessonReply }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}/reply`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content }),
    });
  },

  async deleteReply(cohortSlug: string, lessonId: number, postId: number, replyId: number): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    await apiFetch<void>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}/reply/${replyId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async upvotePost(cohortSlug: string, lessonId: number, postId: number): Promise<{ upvoted: boolean; upvoteCount: number }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ upvoted: boolean; upvoteCount: number }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}/upvote`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async editPost(cohortSlug: string, lessonId: number, postId: number, content: string): Promise<{ post: LessonPost }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ post: LessonPost }>(
      `/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}`,
      {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}` },
        body: JSON.stringify({ content }),
      }
    );
  },

  async editReply(cohortSlug: string, lessonId: number, postId: number, replyId: number, content: string): Promise<{ reply: LessonReply }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ reply: LessonReply }>(
      `/api/curriculum/${cohortSlug}/lesson/${lessonId}/discussion/${postId}/reply/${replyId}`,
      {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}` },
        body: JSON.stringify({ content }),
      }
    );
  },

  async getRecentLessons(): Promise<any[]> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) return [];
    try {
      return await apiFetch<any[]>("/api/progress/recent-lessons", {
        headers: { Authorization: `Bearer ${token}` },
      });
    } catch {
      return [];
    }
  },

  async syncRecentLesson(lessonId: number, cohortSlug: string): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) return;
    try {
      await apiFetch("/api/progress/recent-lessons", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: JSON.stringify({ lessonId, cohortSlug }),
      });
    } catch {
      // Fail silently for background sync
    }
  },
  async generateFlashcards(lessonId: number): Promise<{ flashcards: Flashcard[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ flashcards: Flashcard[] }>(`/api/curriculum/lessons/${lessonId}/generate-flashcards`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Triggers AI quiz generation for a specific lesson or returns existing quiz.
   * Answers/explanations remain hidden on backend until student submits.
   */
  async generateQuiz(lessonId: number): Promise<{ questions: GeneratedQuizQuestion[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ questions: GeneratedQuizQuestion[] }>(`/api/curriculum/lessons/${lessonId}/generate-quiz`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Submits selected answers to backend for evaluation.
   * Returns final score, percentage, correct answer choices, and explanations.
   */
  async evaluateQuiz(lessonId: number, answers: { question_id: number; selected_index: number }[]): Promise<QuizEvaluationResult> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<QuizEvaluationResult>(`/api/curriculum/lessons/${lessonId}/evaluate-quiz`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ answers }),
    });
  },

  async syncVideoDuration(cohortSlug: string, lessonId: number, durationSeconds: number): Promise<{ lessonId: number; estimatedDurationSeconds: number }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) return { lessonId, estimatedDurationSeconds: durationSeconds };
    return apiFetch<{ lessonId: number; estimatedDurationSeconds: number }>(`/api/curriculum/${cohortSlug}/lesson/${lessonId}/sync-duration`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ duration_seconds: durationSeconds }),
    });
  },

  // ── Mentorship 1:1 Sessions ───────────────────────────────────────────────

  async getMentors(cohortSlug?: string): Promise<MentorsListResponse> {
    const query = cohortSlug ? `?cohort=${encodeURIComponent(cohortSlug)}` : "";
    return apiFetch<MentorsListResponse>(`/api/mentorship/mentors${query}`);
  },

  async getMentorSlots(mentorId: number, fromDate: string, toDate: string): Promise<MentorSlotsResponse> {
    return apiFetch<MentorSlotsResponse>(
      `/api/mentorship/mentors/${mentorId}/slots?from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`,
    );
  },

  async getMentorSessions(params?: { role?: "student" | "mentor" | "all"; status?: string; cohort?: string }): Promise<{ sessions: MentorSession[] }> {
    const search = new URLSearchParams();
    if (params?.role) search.set("role", params.role);
    if (params?.status) search.set("status", params.status);
    if (params?.cohort) search.set("cohort", params.cohort);
    const qs = search.toString() ? `?${search.toString()}` : "";
    return apiFetch<{ sessions: MentorSession[] }>(`/api/mentorship/sessions${qs}`);
  },

  async bookMentorSession(payload: {
    mentor_id: number;
    cohort_slug: string;
    start_time: string;
    end_time: string;
    topic: string;
    student_agenda?: string;
  }): Promise<{ session: MentorSession; invites_sent: number }> {
    return apiFetch<{ session: MentorSession; invites_sent: number }>("/api/mentorship/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async rescheduleMentorSession(
    sessionId: number,
    payload: { start_time: string; end_time: string },
  ): Promise<{ session: MentorSession; invites_sent: number }> {
    return apiFetch<{ session: MentorSession; invites_sent: number }>(`/api/mentorship/sessions/${sessionId}/reschedule`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async cancelMentorSession(sessionId: number, reason = ""): Promise<{ session: MentorSession; invites_sent: number }> {
    return apiFetch<{ session: MentorSession; invites_sent: number }>(`/api/mentorship/sessions/${sessionId}/cancel`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    });
  },

  async updateMentorSessionNotes(
    sessionId: number,
    payload: {
      student_notes?: string;
      mentor_notes?: string;
      action_items?: string[];
      status?: "scheduled" | "completed" | "no_show";
    },
  ): Promise<{ session: MentorSession }> {
    return apiFetch<{ session: MentorSession }>(`/api/mentorship/sessions/${sessionId}/notes`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async submitMentorSessionFeedback(
    sessionId: number,
    payload: { rating: number; feedback?: string },
  ): Promise<{ session: MentorSession }> {
    return apiFetch<{ session: MentorSession }>(`/api/mentorship/sessions/${sessionId}/feedback`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async downloadSessionIcs(sessionId: number): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem(AUTH_TOKEN_KEY) : null;
    const res = await fetch(`${API_BASE_URL}/api/mentorship/sessions/${sessionId}/ics`, {
      credentials: "include",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new ApiError("Failed to download calendar invite", res.status);
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = `mentorship-session-${sessionId}.ics`;
    a.click();
    URL.revokeObjectURL(url);
  },

  async getMentorAvailability(): Promise<MentorAvailabilityResponse> {
    return apiFetch<MentorAvailabilityResponse>("/api/mentorship/mentor/availability");
  },

  async updateMentorAvailability(payload: {
    timezone?: string;
    meeting_url?: string;
    buffer_minutes?: number;
    default_session_duration_minutes?: number;
    rules?: Array<{
      day_of_week: number;
      start_time: string;
      end_time: string;
      slot_duration_minutes: number;
      is_active: boolean;
    }>;
  }): Promise<{ mentor: MentorProfile; rules: MentorAvailabilityRule[] }> {
    return apiFetch<{ mentor: MentorProfile; rules: MentorAvailabilityRule[] }>("/api/mentorship/mentor/availability", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  async createMentorOverride(payload: {
    date: string;
    is_unavailable: boolean;
    start_time?: string | null;
    end_time?: string | null;
    reason?: string;
  }): Promise<{ override: MentorAvailabilityOverride }> {
    return apiFetch<{ override: MentorAvailabilityOverride }>("/api/mentorship/mentor/overrides", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deleteMentorOverride(overrideId: number): Promise<void> {
    await apiFetch<void>(`/api/mentorship/mentor/overrides/${overrideId}`, { method: "DELETE" });
  },
};



export interface CurriculumVideo {
  id: number;
  title: string;
  videoUrl: string;
  thumbnailUrl: string;
  durationSeconds: number;
  durationDisplay: string;
  provider: string;
  instructorName: string;
  createdAt: string;
}

export interface CurriculumNotes {
  id: number;
  title: string;
  fileUrl: string;
  fileType: string;
  fileSizeBytes: number;
  fileSizeDisplay: string;
  allowDownload: boolean;
  order: number;
}

export interface CurriculumEmbed {
  id: number;
  title: string;
  embedHtml: string;
  order: number;
}

export interface CurriculumMCQ {
  id: number;
  question: string;
  options: string[];
  order: number;

  correctAnswer?: number;
  explanation?: string;
}

export interface Flashcard {
  id: number;
  front: string;
  back: string;
  order: number;
}

export interface GeneratedQuizQuestion {
  id: number;
  question: string;
  questionType: "mcq" | "true_false";
  options: string[];
  order: number;
}

export interface GeneratedQuizAttempt {
  id: number;
  score: number;
  totalQuestions: number;
  attemptedAt: string;
}

export interface QuizEvaluationResult {
  score: number;
  total_questions: number;
  percentage: number;
  results: {
    question_id: number;
    selected_index: number;
    correct_answer: number;
    is_correct: boolean;
    explanation: string;
  }[];
}

export interface CurriculumLesson {
  id: number;
  title: string;
  description?: string;
  order: number;
  lessonType: "video" | "notes" | "mcq" | "mixed";
  isFreePreview: boolean;
  estimatedDurationSeconds?: number;

  completed?: boolean;

  video?: CurriculumVideo | null;
  notes?: CurriculumNotes[];
  mcqs?: CurriculumMCQ[];
  embeds?: CurriculumEmbed[];
  flashcards?: Flashcard[];
  generatedQuiz?: GeneratedQuizQuestion[];
  quizAttempt?: GeneratedQuizAttempt | null;
}

export interface CurriculumModule {
  id: number;
  title: string;
  description: string;
  order: number;
  isPublished: boolean;
  durationSeconds: number;
  batches: { id: number; name: string }[];
  lessons: CurriculumLesson[];
}

export interface CurriculumResponse {
  cohort: { id: number; name: string; slug: string };
  isEnrolled: boolean;
  modules: CurriculumModule[];
}


export interface VideoNote {
  id: number;
  lessonId: number;
  lessonTitle: string;
  content: string;
  timestamp: number;
  createdAt: string;
}

// Calendar types
export interface CalendarEvent {
  id: number;
  date: string; // YYYY-MM-DD
  event_type: "video" | "notes" | "quiz";
  title: string;
  lesson_id: number;
}

export interface CalendarEventsResponse {
  events: CalendarEvent[];
}

// Knowledge Base types
export interface KnowledgeBaseArticle {
  id: number;
  title: string;
  content: string;
  order: number;
  createdAt: string;
  updatedAt: string;
}

export interface KnowledgeBaseSection {
  id: number;
  title: string;
  order: number;
  articles: KnowledgeBaseArticle[];
}

export interface KnowledgeBase {
  id: number;
  title: string;
  description: string;
  sections: KnowledgeBaseSection[];
}

export interface KnowledgeBaseResponse {
  knowledgeBase: KnowledgeBase;
}

export interface LessonChecklist {
  lessonId: number;
  checklist: {
    videoCompleted: boolean | null;
    notesCompleted: boolean | null;
    mcqCompleted: boolean | null;
    assignmentCompleted: boolean | null;
  };
  completedCount: number;
  totalCount: number;
  lessonComplete: boolean;
  isBookmarked: boolean;
}

export interface BookmarkedLesson {
  id: number;
  lessonId: number;
  lessonTitle: string;
  cohortName: string;
  cohortSlug: string;
  cohortIcon: string;
  bookmarkedAt: string;
}

export interface ProfileUser {
  id: string;
  name: string;
  email: string;
  phone: string;
  avatar: string;
  bio: string;
  linkedinUrl: string;
  githubUrl: string;
  location: string;
  websiteUrl: string;
  dateJoined: string;
}

export interface ProfileLesson {
  id: number;
  title: string;
  lessonType: "video" | "notes" | "mcq" | "mixed";
  completed: boolean;
  completedAt: string | null;
}

export interface ProfileModule {
  id: number;
  title: string;
  order: number;
  lessonsCompleted: number;
  totalLessons: number;
  totalDuration: number;
  completedDuration: number;
  remainingDuration: number;
  lessons: ProfileLesson[];
}

export interface ProfileEnrollment {
  cohortSlug: string;
  cohortName: string;
  cohortIcon: string;
  cohortColor: string;
  status: string;
  enrolledAt: string;
  batchName: string | null;
  batchStartDate: string | null;
  lessonsCompleted: number;
  totalLessons: number;
  totalDuration: number;
  completedDuration: number;
  remainingDuration: number;
  progressPercent: number;
  modules: ProfileModule[];
}

export interface ProfileBadge {
  id: string;
  name: string;
  description: string;
  icon: string;
  unlocked: boolean;
  unlockedAt: string | null;
}

export interface ActivityDayData {
  date: string;
  count: number;
  lessonsWatched?: number;
  mcqAnswered?: number;
  notesTaken?: number;
}

export interface ProfileData {
  user: ProfileUser;
  stats: {
    totalEnrollments: number;
    lessonsCompleted: number;
    totalLessons: number;
    currentStreak: number;
    longestStreak: number;
    totalActiveDays: number;
    mcqAccuracy: number;
    totalMcqAttempts: number;
  };
  enrollments: ProfileEnrollment[];
  activityHeatmap: { date: string; count: number; events: { type: 'lesson' | 'quiz' | 'note' | 'project'; label: string }[] }[];
  recentActivity: { lessonTitle: string; cohortName: string; completedAt: string }[];
  badges: ProfileBadge[];
}

export type {
  PricingPlan,
  CohortsResponse,
  CohortResponse,
};

// ── Showcase types ────────────────────────────────────────────────────────────

export interface ShowcaseFeedback {
  id: number;
  author_name: string;
  author_initials: string;
  is_mentor: boolean;
  content: string;
  created_at: string;
}

export interface ShowcaseProject {
  id: number;
  name: string;
  github_id: string;
  project_github_url: string;
  tech_stack: string[];
  project_title: string;
  short_description: string;
  demo_video_link: string;
  cohort_name: string | null;
  cohort_slug: string | null;
  submitted_at: string;
  feedback: ShowcaseFeedback[];
}

export interface ShowcaseSubmitData {
  name: string;
  email?: string;
  github_id: string;
  project_github_url: string;
  tech_stack: string[];
  project_title: string;
  short_description?: string;
  demo_video_link?: string;
  cohort?: number | null;
  editCount: number;
}

export interface MyShowcaseSubmission {
  id: number;
  project_title: string;
  status: 'pending' | 'approved' | 'rejected';
  submitted_at: string;
}

// ── Discussion / Lecture Thread types ─────────────────────────────────────────

export interface LessonReply {
  id: number;
  content: string;
  authorName: string;
  authorInitials: string;
  isOwn: boolean;
  createdAt: string;
  updatedAt: string;
  isEdited: boolean;
  editCount: number;
}

export interface LessonPost {
  id: number;
  content: string;
  authorName: string;
  authorInitials: string;
  isOwn: boolean;
  isPinned: boolean;
  upvoteCount: number;
  hasUpvoted: boolean;
  replyCount: number;
  replies: LessonReply[];
  createdAt: string;
  updatedAt: string;
  isEdited: boolean;
  editCount: number;
}

// ── Leaderboard types ────────────────────────────────────────────────────────
export interface LeaderboardEntry {
  userId: number;
  name: string;
  avatar: string;
  rank: number;
  score: number;
  lessonsCompleted: number;
  currentStreak: number;
  longestStreak: number;
  totalActiveDays: number;
  mcqScore: number;
  mcqAccuracy: number;
  isCurrentUser: boolean;
  percentile: number | null;
}
export interface LeaderboardResponse {
  cohort: {
    id: number;
    name: string;
    slug: string;
    icon: string;
  };
  totalMembers: number;
  currentUserEntry: LeaderboardEntry | null;
  podium: LeaderboardEntry[];
  entries: LeaderboardEntry[];
  page: number;
  totalPages: number;
  hasNextPage: boolean;
}

// ── Search types ─────────────────────────────────────────────────────────────
export interface SearchItem {
  id: string;
  type: "video" | "notes" | "mcq" | "mixed" | "lesson" | "assignment";
  title: string;
  lessonId: number;
  moduleId: number;
  moduleTitle: string;
  cohortSlug?: string;
}

export interface SearchIndexResponse {
  items: SearchItem[];
}

export async function fetchSearchIndex(cohortSlug?: string): Promise<SearchIndexResponse> {
  return apiFetch<SearchIndexResponse>(`/api/curriculum/${cohortSlug || 'all'}/search-index`);
}


// ── CTF types ───────────────────────────────────────────────────────────────

export type CtfPhase = "upcoming" | "live" | "ended";
export type CtfCategory = "web" | "crypto" | "pwn" | "rev" | "forensics" | "stego" | "osint" | "misc" | "dsa";
export type CtfDifficulty = "easy" | "medium" | "hard" | "insane";

export interface CtfEvent {
  slug: string;
  title: string;
  tagline: string;
  kind: "practice" | "competition";
  team_mode: "solo" | "team";
  max_team_size: number;
  banner_url: string;
  starts_at: string | null;
  ends_at: string | null;
  freeze_at: string | null;
  phase: CtfPhase;
  frozen: boolean;
  registration_open: boolean;
  require_enrollment: boolean;
  cohort_slug: string | null;
  challenge_count: number;
  participant_count: number;
}

export interface CtfTeam {
  id: number;
  name: string;
  is_solo: boolean;
  invite_code?: string;
  members: { name: string; is_captain: boolean }[];
}

export interface CtfEventDetail {
  event: CtfEvent & { description: string; rules: string; prizes: string };
  my_team: CtfTeam | null;
  can_play: boolean | null;
}

export type CtfTier =
  "noob" | "script-kiddie" | "hacker" | "pro-hacker" | "elite-hacker" | "guru" | "omniscient";

export interface CtfChallengeSummary {
  id: number;
  title: string;
  category: CtfCategory;
  difficulty: CtfDifficulty;
  tier: CtfTier;
  points: number;
  solves: number;
  solved: boolean;
  tags: string[];
  hint_count: number;
  file_count: number;
}

export interface CtfHint {
  id: number;
  cost: number;
  unlocked: boolean;
  content: string | null;
}

export interface CtfChallengeDetail {
  id: number;
  title: string;
  category: CtfCategory;
  difficulty: CtfDifficulty;
  description: string;
  author: string;
  tags: string[];
  connection_info: string;
  points: number;
  solves: number;
  solved: boolean;
  attempts: number;
  max_attempts: number;
  files: { id: number; name: string; size: number | null }[];
  hints: CtfHint[];
  recent_solvers: { team: string; solved_at: string; first_blood: boolean }[];
  has_instance?: boolean;
}

export interface CtfInstance {
  status: "pending" | "running" | "stopping" | "stopped" | "failed";
  connection: string;
  expires_at: string;
}

export interface CtfWriteups {
  can_read: boolean;
  can_write: boolean;
  writeups: { id: number; author: string; content: string }[];
  mine: { content: string; is_approved: boolean } | null;
}

export interface CtfProgress {
  score: number;
  solved: number;
  first_bloods: number;
  by_category: Record<string, number>;
  badges: { id: string; label: string }[];
  recent: { title: string; event: string; solved_at: string }[];
}

export interface CtfSubmitResult {
  status: "correct" | "incorrect" | "already_solved";
  message: string;
  points?: number;
  first_blood?: boolean;
}

export interface CtfScoreRow {
  rank: number;
  team_id: number;
  team: string;
  score: number;
  solves: number;
  last_solve_at: string | null;
}

export interface CtfScoreboard {
  rows: CtfScoreRow[];
  my_row?: CtfScoreRow | null;
  timeline: Record<string, { t: string; score: number }[]>;
  frozen: boolean;
  my_team_id: number | null;
  total_teams?: number;
}

export interface CtfGlobalLeaderboard {
  rows: { rank: number; name: string; score: number; solved: number }[];
  me: { score: number; solved: number; by_category: Record<string, number> } | null;
}

// ── Mentorship 1:1 types ────────────────────────────────────────────────────

export type MentorSessionStatus = "scheduled" | "completed" | "cancelled" | "no_show";

export interface MentorAvailabilityRule {
  id?: number;
  day_of_week: number;
  day_label?: string;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  is_active: boolean;
}

export interface MentorAvailabilityOverride {
  id: number;
  date: string;
  is_unavailable: boolean;
  start_time: string | null;
  end_time: string | null;
  reason: string;
  created_at: string;
}

export interface MentorProfile {
  id: number;
  name: string;
  email: string;
  avatar: string;
  headline: string;
  bio: string;
  expertise_tags: string[];
  timezone: string;
  default_session_duration_minutes: number;
  buffer_minutes: number;
  meeting_url: string;
  cohort_slugs: string[];
  availability_rules: MentorAvailabilityRule[];
  is_active: boolean;
}

export interface MentorsListResponse {
  mentors: MentorProfile[];
  is_mentor: boolean;
  student_calendar_feed_url: string;
  mentor_calendar_feed_url: string | null;
}

export interface MentorSlot {
  start_time: string;
  end_time: string;
  duration_minutes: number;
}

export interface MentorSlotsResponse {
  mentor_id: number;
  timezone: string;
  from: string;
  to: string;
  slots: MentorSlot[];
}

export interface MentorSession {
  id: number;
  mentor_id: number;
  mentor_name: string;
  mentor_email: string;
  mentor_avatar: string;
  mentor_headline: string;
  student_id: number;
  student_name: string;
  student_email: string;
  cohort_slug: string;
  cohort_name: string;
  start_time: string;
  end_time: string;
  status: MentorSessionStatus;
  topic: string;
  student_agenda: string;
  meeting_url: string;
  calendar_uid: string;
  ics_sequence: number;
  mentor_notes: string;
  student_notes: string;
  action_items: string[];
  student_rating: number | null;
  student_feedback: string;
  feedback_submitted_at: string | null;
  cancellation_reason: string;
  rescheduled_from: number | null;
  google_calendar_url: string;
  ics_url: string;
  created_at: string;
  updated_at: string;
}

export interface MentorAvailabilityResponse {
  mentor: MentorProfile;
  rules: MentorAvailabilityRule[];
  overrides: MentorAvailabilityOverride[];
}
