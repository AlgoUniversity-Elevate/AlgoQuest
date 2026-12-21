import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PricingCard } from "../PricingCard";
import type { PricingPlan } from "~/lib/api";

vi.mock("lucide-react", () => ({
  Check: () => <span data-testid="check-icon" />,
  Star: () => <span data-testid="star-icon" />,
}));

const mockPlan: PricingPlan = {
  id: 1,
  name: "Pro Cohort",
  slug: "pro-cohort",
  description: "Full access to live sessions and mentorship",
  price: 4999,
  total: 4999,
  original_price: 7999,
  currency: "INR",
  features: ["Live classes", "1:1 mentorship"],
  is_popular: true,
  is_active: true,
  order: 1,
};

describe("PricingCard", () => {
  it("renders plan name, price, and features", () => {
    render(
      <PricingCard
        plan={mockPlan}
        isSelected={false}
        onSelect={vi.fn()}
        onEnroll={vi.fn()}
      />
    );

    expect(screen.getByText("Pro Cohort")).toBeInTheDocument();
    expect(screen.getByText("Full access to live sessions and mentorship")).toBeInTheDocument();
    expect(screen.getByText("Enroll Now")).toBeInTheDocument();
  });

  it("calls onEnroll when enroll button is clicked", async () => {
    const user = userEvent.setup();
    const onEnroll = vi.fn();

    render(
      <PricingCard
        plan={mockPlan}
        isSelected={true}
        onSelect={vi.fn()}
        onEnroll={onEnroll}
      />
    );

    const button = screen.getByRole("button");
    await user.click(button);
    expect(onEnroll).toHaveBeenCalledTimes(1);
  });
});
