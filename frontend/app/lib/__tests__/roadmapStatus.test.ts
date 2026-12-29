// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { getDisplayStatus, MODULE_STATUS_META } from "~/lib/roadmapStatus";

describe("roadmap status mapping", () => {
  it("prioritizes completed and current states", () => {
    expect(getDisplayStatus("completed", false)).toBe("completed");
    expect(getDisplayStatus("completed", true)).toBe("completed");
    expect(getDisplayStatus("in-progress", true)).toBe("current");
  });

  it("maps in-progress and upcoming modules without a current flag", () => {
    expect(getDisplayStatus("in-progress", false)).toBe("in-progress");
    expect(getDisplayStatus("upcoming", false)).toBe("not-started");
    expect(getDisplayStatus("upcoming", true)).toBe("current");
  });

  it("provides distinct connector behavior for completed and upcoming modules", () => {
    expect(MODULE_STATUS_META.completed.connectorDashed).toBe(false);
    expect(MODULE_STATUS_META["not-started"].connectorDashed).toBe(true);
  });
});
