// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { api } from "~/lib/api";
import { resolveSiteUrl } from "~/lib/utils";

export async function loader() {
  const siteUrl = resolveSiteUrl();
  // Fetch cohorts from API
  const { cohorts } = await api.getCohorts();

  const staticPages = [
    { url: "/", priority: "1.0", changefreq: "weekly" },
  ];

  const cohortPages = cohorts.map((cohort) => ({
    url: `/cohort/${cohort.slug}`,
    priority: "0.8",
    changefreq: "weekly",
  }));

  const allPages = [...staticPages, ...cohortPages];

  const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${allPages
  .map(
    (page) => `  <url>
    <loc>${siteUrl}${page.url}</loc>
    <changefreq>${page.changefreq}</changefreq>
    <priority>${page.priority}</priority>
  </url>`
  )
  .join("\n")}
</urlset>`;

  return new Response(sitemap, {
    headers: {
      "Content-Type": "application/xml",
      "Cache-Control": "public, max-age=3600",
    },
  });
}
