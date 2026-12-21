// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { LogoMarquee, LogoGrid, fitLogo } from "~/components/vsl/LogoMarquee";

vi.mock("~/lib/theme", () => ({
  useTheme: () => ({ colorMode: "dark" }),
}));

describe("fitLogo", () => {
  it("normalizes wide wordmarks to a consistent optical area", () => {
    const standard = fitLogo(160, 60); // 2.67:1
    const wide = fitLogo(300, 100); // 3:1
    const wider = fitLogo(400, 100); // 4:1

    expect(standard).toEqual({ width: 80, height: 30 });
    expect(wide).toEqual({ width: 85, height: 28 });
    expect(wider).toEqual({ width: 98, height: 24 });

    for (const { width, height } of [standard, wide, wider]) {
      expect(width * height).toBeGreaterThanOrEqual(2300);
      expect(width * height).toBeLessThanOrEqual(2500);
    }
  });

  it("gives compact and square logos balanced size within max height", () => {
    expect(fitLogo(100, 100)).toEqual({ width: 40, height: 40 });
    expect(fitLogo(150, 100)).toEqual({ width: 60, height: 40 });
  });

  it("clamps ultra-wide and tall logos within container bounds", () => {
    const ultraWide = fitLogo(1000, 100);
    expect(ultraWide.width).toBe(132);
    expect(ultraWide.height).toBeLessThanOrEqual(40);
    expect(ultraWide.height).toBeGreaterThanOrEqual(1);

    const tall = fitLogo(100, 400);
    expect(tall.height).toBe(40);
    expect(tall.width).toBeLessThanOrEqual(132);
    expect(tall.width).toBeGreaterThanOrEqual(1);
  });

  it("returns safe fallback dimensions for invalid inputs", () => {
    const fallback = { width: 79, height: 24 };
    expect(fitLogo(0, 100)).toEqual(fallback);
    expect(fitLogo(100, 0)).toEqual(fallback);
    expect(fitLogo(-50, 50)).toEqual(fallback);
    expect(fitLogo(Number.NaN, 100)).toEqual(fallback);
    expect(fitLogo(Number.POSITIVE_INFINITY, 100)).toEqual(fallback);
  });
});

describe("LogoMarquee & LogoGrid", () => {
  const OriginalImage = globalThis.Image;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    globalThis.Image = OriginalImage;
  });

  function mockImageLoader(
    dimensions: Record<string, { width: number; height: number } | "error">,
  ) {
    class MockImage {
      naturalWidth = 0;
      naturalHeight = 0;
      crossOrigin: string | null = null;
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;

      set src(url: string) {
        const entry = dimensions[url];
        queueMicrotask(() => {
          if (!entry || entry === "error") {
            this.onerror?.();
            return;
          }
          this.naturalWidth = entry.width;
          this.naturalHeight = entry.height;
          this.onload?.();
        });
      }
    }
    globalThis.Image = MockImage as unknown as typeof Image;
  }

  it("renders title and fallback text when logo URL is omitted", () => {
    render(
      <LogoMarquee
        title="Trusted By"
        logos={[{ name: "Acme Corp" }]}
        twoRows={false}
      />,
    );

    expect(screen.getByText("Trusted By")).toBeInTheDocument();
    expect(screen.getAllByText("Acme Corp").length).toBeGreaterThan(0);
  });

  it("applies normalized dimensions across mixed aspect ratios in LogoGrid", async () => {
    mockImageLoader({
      "https://example.com/square.png": { width: 200, height: 200 },
      "https://example.com/wide.png": { width: 300, height: 100 },
    });

    render(
      <LogoGrid
        logos={[
          { name: "SquareCo", logo: "https://example.com/square.png" },
          { name: "WideCo", logo: "https://example.com/wide.png" },
        ]}
      />,
    );

    const squareImg = screen.getByAltText("SquareCo");
    const wideImg = screen.getByAltText("WideCo");

    await waitFor(() => {
      expect(squareImg).toHaveStyle({ width: "40px", height: "40px" });
      expect(wideImg).toHaveStyle({ width: "85px", height: "28px" });
    });
  });

  it("falls back to text on image error and recovers when logo URL changes", async () => {
    mockImageLoader({
      "https://example.com/broken.png": "error",
      "https://example.com/fixed.png": { width: 160, height: 60 },
    });

    const { rerender } = render(
      <LogoGrid
        logos={[{ name: "RetryCo", logo: "https://example.com/broken.png" }]}
      />,
    );

    await waitFor(() => {
      expect(screen.getByText("RetryCo")).toBeInTheDocument();
    });

    rerender(
      <LogoGrid
        logos={[{ name: "RetryCo", logo: "https://example.com/fixed.png" }]}
      />,
    );

    const img = await screen.findByAltText("RetryCo");
    await waitFor(() => {
      expect(img).toHaveStyle({ width: "80px", height: "30px" });
    });
  });
});
