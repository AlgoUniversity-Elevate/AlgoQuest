/**
 * API Client for the Cohort App
 *
 * This module provides a centralized API client that abstracts all data fetching.
 * All data is fetched from the Django backend.
 */

// Configuration - Django backend URL
// In dev, Vite proxy forwards /api and /media to Django (see vite.config.ts).
// In production, set VITE_API_BASE_URL to the backend origin (e.g. https://api.example.com).
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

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

interface OrderResponse {
  orderId: string;
  amount: number;
  currency: string;
  applicationId: string;
}

interface PaymentVerifyResponse {
  success: boolean;
  message: string;
  paymentId?: string;
}

// Auth types
export interface User {
  id: string;
  email: string;
  name: string;
  phone?: string;
  avatar?: string;
  isStaff?: boolean;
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
  paymentId?: string;
  orderId?: string;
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

  const headers = {
    ...authHeader,
    ...options?.headers,
  } as Record<string, string>;

  if (!(options?.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    credentials: "include",
    headers,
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
    const data = await response.json().catch(() => ({ error: "Request failed" }));
    throw new ApiError(data.error || `HTTP ${response.status}`, response.status, data);
  }

  // 204 No Content (e.g. DELETE endpoints) has no body — calling .json() on
  // it throws "Unexpected end of JSON input" even though the request succeeded.
  if (response.status === 204) {
    return undefined as T;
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

  /**
   * Create a payment order
   * Note: This uses the existing Razorpay integration
   */
  async createOrder(data: {
    name: string;
    email: string;
    phone: string;
    cohortId: string;
    paymentPlan: string;
    amount: number;
  }): Promise<OrderResponse> {
    return apiFetch<OrderResponse>("/api/order", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  /**
   * Verify payment after Razorpay callback
   * Note: This uses the existing Razorpay integration
   */
  async verifyPayment(data: {
    razorpay_order_id: string;
    razorpay_payment_id: string;
    razorpay_signature: string;
    applicationId: string;
  }): Promise<PaymentVerifyResponse> {
    return apiFetch<PaymentVerifyResponse>("/api/payment/verify", {
      method: "POST",
      body: JSON.stringify(data),
    });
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
    paymentId?: string;
    orderId?: string;
    amount: number;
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

  async submitAssignment(cohortSlug: string, assignmentId: number, formData: FormData): Promise<{ submission: AssignmentSubmission }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ submission: AssignmentSubmission }>(`/api/curriculum/${cohortSlug}/assignments/${assignmentId}/submit`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
  },

  async getMyAssignments(): Promise<{ upcoming: (CurriculumAssignment & { cohortSlug: string })[]; submitted: (CurriculumAssignment & { cohortSlug: string })[]; overdue: (CurriculumAssignment & { cohortSlug: string })[]; graded: (CurriculumAssignment & { cohortSlug: string })[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ upcoming: (CurriculumAssignment & { cohortSlug: string })[]; submitted: (CurriculumAssignment & { cohortSlug: string })[]; overdue: (CurriculumAssignment & { cohortSlug: string })[]; graded: (CurriculumAssignment & { cohortSlug: string })[] }>("/api/progress/my-assignments", {
      headers: { Authorization: `Bearer ${token}` },
    });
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


  // ── Mentor Assignment APIs ────────────────────────────────────────────────

  async getMentorModuleAssignments(cohortSlug: string, moduleId: number): Promise<{ assignments: CurriculumAssignment[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ assignments: CurriculumAssignment[] }>(`/api/curriculum/${cohortSlug}/modules/${moduleId}/assignments`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  /**
   * Single-assignment detail — same endpoint assignment editing already
   * uses for PATCH, just called for GET here. Its statistics include
   * avgMarks/pendingGrading, which the module-level list endpoint doesn't
   * compute — used to build the mentor dashboard's summary cards.
   */
  async getMentorAssignmentDetail(cohortSlug: string, assignmentId: number): Promise<{ assignment: CurriculumAssignment }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ assignment: CurriculumAssignment }>(`/api/curriculum/${cohortSlug}/assignments/${assignmentId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async createMentorAssignment(cohortSlug: string, moduleId: number, formData: FormData): Promise<{ assignment: CurriculumAssignment }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ assignment: CurriculumAssignment }>(`/api/curriculum/${cohortSlug}/modules/${moduleId}/assignments`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
  },

  async updateMentorAssignment(cohortSlug: string, assignmentId: number, formData: FormData): Promise<{ assignment: CurriculumAssignment }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ assignment: CurriculumAssignment }>(`/api/curriculum/${cohortSlug}/assignments/${assignmentId}`, {
      method: "PATCH",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
  },

  async deleteMentorAssignment(cohortSlug: string, assignmentId: number): Promise<void> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    await apiFetch<void>(`/api/curriculum/${cohortSlug}/assignments/${assignmentId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async getMentorAssignmentSubmissions(cohortSlug: string, assignmentId: number): Promise<{ submissions: AssignmentSubmission[] }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ submissions: AssignmentSubmission[] }>(`/api/curriculum/${cohortSlug}/assignments/${assignmentId}/submissions`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async gradeMentorSubmission(cohortSlug: string, submissionId: number, data: { obtainedMarks: number, feedback: string }): Promise<{ submission: AssignmentSubmission }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ submission: AssignmentSubmission }>(`/api/curriculum/${cohortSlug}/submissions/${submissionId}/grade`, {
      method: "PATCH",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    });
  },

  /** Save a recently-viewed lesson to localStorage (fire-and-forget, no backend call). */
  async addRecentLesson(lesson: {
    lessonId: number;
    lessonTitle: string;
    lessonUrl: string;
    cohortSlug: string;
    cohortName: string;
    type: string;
    moduleId: number;
  }): Promise<void> {
    if (typeof window === "undefined") return;
    const STORAGE_KEY = "recent_lessons";
    const MAX = 5;
    try {
      const existing: typeof lesson[] = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      const filtered = existing.filter((l) => l.lessonId !== lesson.lessonId);
      const updated = [{ ...lesson, viewedAt: new Date().toISOString() }, ...filtered].slice(0, MAX);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
    } catch {
      // localStorage unavailable — skip silently
    }
  },

  /** Alias for getCurriculum used by the mentor dashboard. */
  async getCohortCurriculum(cohortSlug: string) {
    return this.getCurriculum(cohortSlug);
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
  assignments?: CurriculumAssignment[];
}

export interface CurriculumResponse {
  cohort: { id: number; name: string; slug: string };
  isEnrolled: boolean;
  modules: CurriculumModule[];
}

export interface SubmissionAttempt {
  id: number;
  attemptNumber: number;
  textAnswer?: string;
  fileUploadUrl?: string;
  submittedAt: string;
}

export interface AssignmentSubmission {
  id: number;
  studentId: number;
  studentName: string;
  studentEmail: string;
  obtainedMarks?: number;
  feedback?: string;
  gradedAt?: string;
  gradedById?: number;
  status: "NOT_SUBMITTED" | "SUBMITTED" | "LATE" | "GRADED";
  attempts: SubmissionAttempt[];
  latestAttempt?: SubmissionAttempt;
}

export interface CurriculumAssignment {
  id: number;
  module: number;
  title: string;
  description: string;
  attachmentUrl?: string;
  dueDate: string;
  allowLateSubmission: boolean;
  maxMarks: number;
  publishedAt?: string;
  createdById: number;
  createdAt: string;
  updatedAt: string;
  mySubmission?: AssignmentSubmission;
  status: "NOT_SUBMITTED" | "SUBMITTED" | "LATE" | "GRADED";
  statistics?: {
    total_enrolled: number;
    total_submitted: number;
    pending_grading: number;
    late_submissions: number;
    graded_count: number;
    submission_rate: number;
    avg_marks: number;
    highest_marks: number;
    lowest_marks: number;
  };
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
  OrderResponse,
  PaymentVerifyResponse,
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
