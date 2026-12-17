// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { Instructor, Testimonial, FAQ, PainPoint, Transformation } from "~/lib/api";

export const DEFAULT_MENTORS: Instructor[] = [
  {
    name: "Sample Mentor",
    role: "Mentor",
    bio: "Placeholder mentor profile. Add real mentors in the Django admin under Content > Instructors.",
    image: "https://api.dicebear.com/7.x/avataaars/svg?seed=mentor",
    achievementBadges: [],
    experienceLogos: [],
    linkedinUrl: "",
  },
];

export const DEFAULT_TESTIMONIALS: Testimonial[] = [
  {
    id: 100,
    name: "Sample Learner",
    role: "Software Engineer",
    company: "Example Co.",
    image: "https://randomuser.me/api/portraits/men/32.jpg",
    content: "Sample testimonial text. Replace it from the Django admin.",
    rating: 5,
    featured: true,
    type: "text",
  },
];

export const DEFAULT_FAQS: FAQ[] = [
  {
    question: "What is the time commitment required?",
    answer: "Our cohort programs require approximately 10-15 hours per week. This includes live sessions, self-paced learning, and project work.",
  },
  {
    question: "What kind of support do I get?",
    answer: "You'll have access to industry mentors, teaching assistants, and a peer community. We offer 1-on-1 mentorship sessions, code reviews, and career guidance.",
  },
  {
    question: "Will I get a certificate?",
    answer: "Yes, you'll receive a verified certificate upon successful completion of the cohort that you can share on LinkedIn and with employers.",
  },
];

export const DEFAULT_PAIN_POINTS: PainPoint[] = [
  {
    iconName: "Frown",
    title: "Stuck in tutorial hell",
    description: "Watching 100+ hours but can't build anything real",
  },
  {
    iconName: "XCircle",
    title: "Rejected in interviews",
    description: "Applied to 50+ companies, rejected from all",
  },
  {
    iconName: "RefreshCw",
    title: "Building CRUD apps",
    description: "While others build systems serving millions",
  },
  {
    iconName: "Compass",
    title: "No mentor or guidance",
    description: "Learning alone without feedback or direction",
  },
];

export const DEFAULT_TRANSFORMATIONS: Transformation[] = [
  { before: "Watching tutorials", after: "Building production systems" },
  { before: "Applying to 100 jobs", after: "Interviewing with confidence" },
  { before: "Imposter syndrome", after: "Confident engineer" },
];

