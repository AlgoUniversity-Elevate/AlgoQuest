import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { FAQSection } from "~/components/sections/FAQSection";

// Mock animation component so tests don't rely on framer/motion
vi.mock("~/components/animations", () => ({
  ScrollReveal: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("lucide-react", () => ({
  ChevronDown: () => <span data-testid="chevron" />,
}));

describe("FAQSection", () => {
  it("renders the section heading", () => {
    render(<MemoryRouter><FAQSection /></MemoryRouter>);
    expect(screen.getByText(/before you/i)).toBeInTheDocument();
  });

  it("renders default FAQ questions", () => {
    render(<MemoryRouter><FAQSection /></MemoryRouter>);
    expect(screen.getByText(/Are enrollments open right now\?/i)).toBeInTheDocument();
    expect(screen.getByText(/live cohort and a self-paced course/i)).toBeInTheDocument();
  });

  it("renders custom FAQ items when provided", () => {
    const faqs = [
      { question: "Custom Q?", answer: "Custom A." },
    ];
    render(<MemoryRouter><FAQSection faqs={faqs} /></MemoryRouter>);
    expect(screen.getByText("Custom Q?")).toBeInTheDocument();
  });

  it("first item is open by default (answer visible)", () => {
    const faqs = [
      { question: "Q1", answer: "A1" },
      { question: "Q2", answer: "A2" },
    ];
    render(<MemoryRouter><FAQSection faqs={faqs} /></MemoryRouter>);
    const firstButton = screen.getByRole("button", { name: /Q1/i });
    expect(firstButton).toHaveAttribute("aria-expanded", "true");
  });

  it("toggles FAQ item open/closed on click", async () => {
    const user = userEvent.setup();
    const faqs = [
      { question: "Q1", answer: "A1" },
      { question: "Q2", answer: "A2" },
    ];
    render(<MemoryRouter><FAQSection faqs={faqs} /></MemoryRouter>);
    const btn2 = screen.getByRole("button", { name: /Q2/i });
    expect(btn2).toHaveAttribute("aria-expanded", "false");
    await user.click(btn2);
    expect(btn2).toHaveAttribute("aria-expanded", "true");
  });

  it("closes an open item when clicked again", async () => {
    const user = userEvent.setup();
    const faqs = [{ question: "Q1", answer: "A1" }];
    render(<MemoryRouter><FAQSection faqs={faqs} /></MemoryRouter>);
    const btn = screen.getByRole("button", { name: /Q1/i });
    expect(btn).toHaveAttribute("aria-expanded", "true");
    await user.click(btn);
    expect(btn).toHaveAttribute("aria-expanded", "false");
  });

  it("renders the section with id='faq'", () => {
    render(<MemoryRouter><FAQSection /></MemoryRouter>);
    expect(document.getElementById("faq")).toBeInTheDocument();
  });
});
