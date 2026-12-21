import { describe, it, expect, vi } from "vitest";
import { render } from "@testing-library/react";
import { WatermarkOverlay } from "~/components/curriculum/WatermarkOverlay";

vi.mock("~/hooks/useCanvasWatermark", () => ({
  useCanvasWatermark: vi.fn(() => ({
    containerRef: { current: null },
  })),
}));

import { useCanvasWatermark } from "~/hooks/useCanvasWatermark";

describe("WatermarkOverlay Component", () => {
  it("initializes useCanvasWatermark hook with user props and opacity", () => {
    const { container } = render(
      <WatermarkOverlay
        userName="Anjali"
        userEmail="anjali@example.com"
        userPhone="9876543210"
      />
    );

    expect(useCanvasWatermark).toHaveBeenCalledWith({
      userName: "Anjali",
      userEmail: "anjali@example.com",
      userPhone: "9876543210",
      opacity: 0.33,
    });

    expect(container.firstChild).toHaveClass("absolute", "inset-0", "pointer-events-none");
    expect(container.firstChild).toHaveAttribute("aria-hidden", "true");
  });
});
