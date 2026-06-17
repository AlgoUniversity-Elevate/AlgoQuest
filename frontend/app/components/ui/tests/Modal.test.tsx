import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Modal } from "../Modal";

vi.mock("motion/react", () => ({
  AnimatePresence: ({ children }: { children: ReactNode }) => <>{children}</>,
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  },
}));

afterEach(() => {
  cleanup();
  document.body.style.overflow = "";
  vi.clearAllMocks();
});

describe("Modal", () => {
  it("renders content and locks scrolling while open", () => {
    const { rerender } = render(
      <Modal
        isOpen
        onClose={vi.fn()}
        title="Settings"
        description="Edit details"
      >
        Body
      </Modal>,
    );

    expect(screen.getByText("Settings")).toBeInTheDocument();
    expect(screen.getByText("Edit details")).toBeInTheDocument();
    expect(screen.getByText("Body")).toBeInTheDocument();
    expect(document.body.style.overflow).toBe("hidden");

    rerender(
      <Modal isOpen={false} onClose={vi.fn()} title="Settings">
        Body
      </Modal>,
    );

    expect(document.body.style.overflow).toBe("");
  });

  it("closes on escape and close button", () => {
    const onClose = vi.fn();

    render(
      <Modal isOpen onClose={onClose} title="Settings">
        Body
      </Modal>,
    );

    fireEvent.keyDown(document, { key: "Escape" });
    fireEvent.click(screen.getByRole("button", { name: /close modal/i }));

    expect(onClose).toHaveBeenCalledTimes(2);
  });
});
