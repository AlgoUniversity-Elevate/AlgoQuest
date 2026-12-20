// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { type RouteConfig, index, route } from "@react-router/dev/routes";

export default [
  index("routes/home.tsx"),
  route("cohort/:slug", "routes/cohort.$slug.tsx"),
  route("cohort/:slug/curriculum", "routes/cohort.$slug.curriculum.tsx"),
  route("cohort/:slug/hub", "routes/cohort.$slug.hub.tsx"),
  route("cohort/:slug/knowledge-base", "routes/cohort.$slug.knowledge-base.tsx"),
  route("cohort/:slug/leaderboard", "routes/cohort.$slug.leaderboard.tsx"),
  route("cohort/:slug/problems", "routes/cohort.$slug.problems.tsx"),
  route("cohort/:slug/problems/:problemSlug", "routes/cohort.$slug.problems.$problemSlug.tsx"),
  route("cohort/:slug/notes", "routes/cohort.$slug.notes.tsx"),
  route("cohort/:slug/bookmarks", "routes/cohort.$slug.bookmarks.tsx"),
  // User pages
  route("dashboard", "routes/dashboard.tsx"),
  route("profile", "routes/profile.tsx"),
  // Auth flows
  route("signin", "routes/signin.tsx"),
  route("signup", "routes/signup.tsx"),
  route("forgot-password", "routes/forgot-password.tsx"),
  route("reset-password", "routes/reset-password.tsx"),
  // Showcase
  route("showcase", "routes/showcase.tsx"),
  route("showcase/:id", "routes/showcase.$id.tsx"),
  // CTF arena
  route("ctf", "routes/ctf.tsx"),
  route("ctf/:slug", "routes/ctf.$slug.tsx"),
  // Legal pages
  route("privacy", "routes/privacy.tsx"),
  route("faq", "routes/faq.tsx"),
] satisfies RouteConfig;
