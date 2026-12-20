// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { http, HttpResponse } from "msw";

export const handlers = [
  http.get("*/api/cohorts", () => HttpResponse.json({ cohorts: [] })),
  http.get("*/api/content/landing", () =>
    HttpResponse.json({ error: "Not found" }, { status: 404 })
  ),
  http.all("*", ({ request }) => {
    console.error(`No mock for ${request.method} ${request.url}`);
    return HttpResponse.error();
  }),
];
