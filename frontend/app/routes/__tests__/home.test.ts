// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { server } from "~/__tests__/msw/server";
import { loader } from "../home";

const cohort = { id: "1", slug: "ai-engineering", name: "AI Engineering" };

const cohortsHandler = http.get("*/api/cohorts", () =>
  HttpResponse.json({ cohorts: [cohort] })
);

describe("home loader", () => {
  it("returns cohorts and landing content", async () => {
    server.use(
      cohortsHandler,
      http.get("*/api/content/landing", () =>
        HttpResponse.json({ hero: { title: "Learn" } })
      )
    );

    const { cohorts, content } = await loader();

    expect(cohorts.map((c) => c.slug)).toEqual(["ai-engineering"]);
    expect(content).toEqual({ hero: { title: "Learn" } });
  });

  it.each([
    { failure: "a server error", resolver: () => new HttpResponse(null, { status: 500 }) },
    { failure: "a network failure", resolver: () => HttpResponse.error() },
  ])("returns no cohorts after $failure", async ({ resolver }) => {
    server.use(http.get("*/api/cohorts", resolver));

    const { cohorts } = await loader();

    expect(cohorts).toEqual([]);
  });

  it("returns null content when the landing request fails", async () => {
    server.use(
      cohortsHandler,
      http.get("*/api/content/landing", () => HttpResponse.error())
    );

    const { cohorts, content } = await loader();

    expect(cohorts).toHaveLength(1);
    expect(content).toBeNull();
  });
});
