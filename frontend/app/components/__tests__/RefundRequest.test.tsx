import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { ToastProvider } from "~/lib/toast";
import { RefundRequest } from "~/components/RefundRequest";
import { api, type Enrollment } from "~/lib/api";

vi.mock("~/lib/api", async (orig) => {
  const actual = await orig<typeof import("~/lib/api")>();
  return {
    ...actual,
    api: { getRefundEligibility: vi.fn(), requestRefund: vi.fn() },
  };
});

const enrollment: Enrollment = {
  id: "1", userId: "1", cohortId: "1", cohortSlug: "c", amount: 500,
  status: "active", enrolledAt: new Date().toISOString(),
};

const renderIt = (props = {}) =>
  render(
    <ToastProvider>
      <RefundRequest enrollment={enrollment} {...props} />
    </ToastProvider>,
  );

describe("RefundRequest", () => {
  beforeEach(() => vi.clearAllMocks());

  it("renders nothing for free enrollments", () => {
    const { container } = render(
      <ToastProvider>
        <RefundRequest enrollment={{ ...enrollment, amount: 0 }} />
      </ToastProvider>,
    );
    expect(container.textContent).toBe("");
  });

  it("shows pending state", () => {
    renderIt({ refund: { id: "9", enrollmentId: "1", status: "pending" } });
    expect(screen.getByTestId("refund-pending")).toBeInTheDocument();
  });

  it("shows the policy reason when ineligible", async () => {
    vi.mocked(api.getRefundEligibility).mockResolvedValue({
      eligible: false, reason: "The 7-day refund window has passed.",
      progressPercent: 0, daysLeft: 0, windowDays: 7, maxProgressPercent: 10,
    });
    renderIt();
    fireEvent.click(screen.getByText("Request a refund"));
    expect(await screen.findByTestId("refund-ineligible")).toHaveTextContent("window has passed");
  });

  it("submits a request when eligible", async () => {
    vi.mocked(api.getRefundEligibility).mockResolvedValue({
      eligible: true, reason: "", progressPercent: 0, daysLeft: 5, windowDays: 7, maxProgressPercent: 10,
    });
    vi.mocked(api.requestRefund).mockResolvedValue({ refund: { id: "9" } as never });
    const onRequested = vi.fn();
    renderIt({ onRequested });
    fireEvent.click(screen.getByText("Request a refund"));
    fireEvent.change(await screen.findByLabelText(/reason/i), { target: { value: "oops" } });
    fireEvent.click(screen.getByText("Submit request"));
    await waitFor(() => expect(api.requestRefund).toHaveBeenCalledWith("1", "oops"));
    expect(onRequested).toHaveBeenCalled();
  });
});
