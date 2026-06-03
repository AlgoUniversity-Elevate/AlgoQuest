/**
 * API Client for the Cohort App
 *
 * This module provides a centralized API client that abstracts all data fetching.
 * All data is fetched from the Django backend.
 */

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
}

export interface AuthResponse {
  user: User;
  token: string;
}

export interface AuthError {
  error: string;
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

/**
 * Fetch wrapper with error handling
 */
async function apiFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: "Request failed" }));
    throw new Error(error.error || `HTTP ${response.status}`);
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
  async login(email: string, password: string): Promise<AuthResponse> {
    return apiFetch<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  /**
   * Sign up with name, email, phone, and password
   */
  async signup(name: string, email: string, phone: string, password: string): Promise<AuthResponse> {
    return apiFetch<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ name, email, phone, password }),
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

  async submitMCQ(
    _cohortSlug: string,
    _lessonId: number,
    _mcqId: number,
    _selectedAnswer: number
  ): Promise<{ correct: boolean; correctAnswer: number; explanation: string }> {

    throw new Error("MCQ submission not yet implemented");
  },

  async fetchProfile(): Promise<ProfileData> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<ProfileData>("/api/profile", {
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

  async markLessonComplete(lessonId: number): Promise<{ completed: boolean; streakDay: number }> {
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    if (!token) throw new Error("Not authenticated");
    return apiFetch<{ completed: boolean; streakDay: number }>(
      `/api/progress/lesson/${lessonId}/complete`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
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
  // Content — absent for locked lessons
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
  batches: { id: number; name: string }[];
  lessons: CurriculumLesson[];
}

export interface CurriculumResponse {
  cohort: { id: number; name: string; slug: string };
  isEnrolled: boolean;
  modules: CurriculumModule[];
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

export interface KnowledgeBase {
  id: number;
  title: string;
  description: string;
  articles: KnowledgeBaseArticle[];
}

export interface KnowledgeBaseResponse {
  knowledgeBase: KnowledgeBase;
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
  activityHeatmap: { date: string; count: number }[];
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

