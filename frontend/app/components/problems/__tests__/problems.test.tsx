// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { DifficultyBadge, SolveStatusIcon, VerdictBadge } from "../Badges";
import { formatRuntimeMs, LANGUAGE_LABELS } from "~/lib/problems";

describe("Coding problems badges and helpers", () => {
  it("renders difficulty badges", () => {
    const { rerender } = render(<DifficultyBadge difficulty="easy" />);
    expect(screen.getByText("Easy")).toBeInTheDocument();

    rerender(<DifficultyBadge difficulty="medium" />);
    expect(screen.getByText("Medium")).toBeInTheDocument();

    rerender(<DifficultyBadge difficulty="hard" />);
    expect(screen.getByText("Hard")).toBeInTheDocument();
  });

  it("renders verdict badges in full and compact modes", () => {
    const { rerender } = render(<VerdictBadge verdict="AC" />);
    expect(screen.getByText("Accepted")).toBeInTheDocument();

    rerender(<VerdictBadge verdict="TLE" />);
    expect(screen.getByText("Time Limit Exceeded")).toBeInTheDocument();

    rerender(<VerdictBadge verdict="WA" compact />);
    expect(screen.getByText("WA")).toBeInTheDocument();

    rerender(<VerdictBadge verdict="RE" compact />);
    expect(screen.getByText("RE")).toBeInTheDocument();
  });

  it("renders accessible solve status icons", () => {
    const { rerender } = render(<SolveStatusIcon status="solved" />);
    expect(screen.getByLabelText("Solved")).toBeInTheDocument();

    rerender(<SolveStatusIcon status="attempted" />);
    expect(screen.getByLabelText("Attempted")).toBeInTheDocument();

    rerender(<SolveStatusIcon status="unsolved" />);
    expect(screen.getByLabelText("Unsolved")).toBeInTheDocument();
  });

  it("formats runtimes and language labels", () => {
    expect(formatRuntimeMs(null)).toBe("—");
    expect(formatRuntimeMs(42)).toBe("42 ms");
    expect(formatRuntimeMs(1250)).toBe("1.25s");
    expect(LANGUAGE_LABELS.python).toBe("Python 3");
  });
});
