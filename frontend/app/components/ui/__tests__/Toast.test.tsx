import { describe, it, expect, vi } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Toaster } from "~/components/ui/Toast";
import { ToastProvider, useToast } from "~/lib/toast";

vi.mock("lucide-react", () => ({
  CheckCircle: () => <span data-testid="check-circle-icon" />,
  AlertCircle: () => <span data-testid="alert-circle-icon" />,
  X: () => <span data-testid="x-icon" />,
}));

function TestToastTrigger() {
  const { success, error } = useToast();
  return (
    <div>
      <button onClick={() => success("Action completed successfully!")}>Trigger Success</button>
      <button onClick={() => error("Something went wrong!")}>Trigger Error</button>
      <Toaster />
    </div>
  );
}

describe("Toaster Component", () => {
  it("renders nothing initially when there are no toasts", () => {
    const { container } = render(
      <ToastProvider>
        <Toaster />
      </ToastProvider>
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("renders a success toast notification with icon and message", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <TestToastTrigger />
      </ToastProvider>
    );

    await user.click(screen.getByRole("button", { name: "Trigger Success" }));

    expect(screen.getByText("Action completed successfully!")).toBeInTheDocument();
    expect(screen.getByTestId("check-circle-icon")).toBeInTheDocument();
  });

  it("renders an error toast notification with icon and message", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <TestToastTrigger />
      </ToastProvider>
    );

    await user.click(screen.getByRole("button", { name: "Trigger Error" }));

    expect(screen.getByText("Something went wrong!")).toBeInTheDocument();
    expect(screen.getByTestId("alert-circle-icon")).toBeInTheDocument();
  });

  it("announces toasts via a polite status live region", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <TestToastTrigger />
      </ToastProvider>
    );

    await user.click(screen.getByRole("button", { name: "Trigger Success" }));

    const container = screen.getByRole("status");
    expect(container).toHaveAttribute("aria-live", "polite");
    expect(container).toContainElement(
      screen.getByText("Action completed successfully!")
    );
  });

  it("dismisses a toast when the dismiss button is clicked", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <TestToastTrigger />
      </ToastProvider>
    );

    await user.click(screen.getByRole("button", { name: "Trigger Success" }));
    expect(screen.getByText("Action completed successfully!")).toBeInTheDocument();

    const dismissButton = screen.getByRole("button", { name: "Dismiss notification" });
    await user.click(dismissButton);

    expect(screen.queryByText("Action completed successfully!")).not.toBeInTheDocument();
  });
});
