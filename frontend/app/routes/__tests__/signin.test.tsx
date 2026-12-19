// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";

const navigateMock = vi.hoisted(() => vi.fn());
const authState = vi.hoisted(() => ({
  isAuthenticated: false,
  isLoading: false,
}));

vi.mock("react-router", async () => {
  const actual = await vi.importActual<typeof import("react-router")>("react-router");
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock("~/lib/auth", () => ({
  useAuth: () => authState,
}));

vi.mock("~/components/auth", () => ({
  LoginForm: ({ onSuccess }: { onSuccess?: () => void }) => (
    <button type="button" onClick={onSuccess}>
      Complete login
    </button>
  ),
}));

vi.mock("~/components/ui/BrandLogo", () => ({
  BrandLogo: () => <div data-testid="brand-logo" />,
}));

import SignIn from "~/routes/signin";

function renderSignIn(entry: string) {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <SignIn />
    </MemoryRouter>
  );
}

describe("SignIn redirect safety", () => {
  beforeEach(() => {
    navigateMock.mockReset();
    authState.isAuthenticated = false;
    authState.isLoading = false;
  });

  it("keeps a same-site path for an authenticated user", async () => {
    authState.isAuthenticated = true;

    renderSignIn("/signin?redirect=/cohorts/system-design");

    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith("/cohorts/system-design", {
        replace: true,
      })
    );
  });

  it("falls back to the dashboard for an absolute URL redirect", async () => {
    authState.isAuthenticated = true;

    renderSignIn("/signin?redirect=https://example.com");

    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith("/dashboard", { replace: true })
    );
  });

  it("keeps a same-site path after login", async () => {
    const user = userEvent.setup();
    renderSignIn("/signin?redirect=/profile");

    await user.click(screen.getByRole("button", { name: "Complete login" }));

    expect(navigateMock).toHaveBeenCalledWith("/profile", { replace: true });
  });

  it("falls back to the dashboard for a protocol-relative redirect after login", async () => {
    const user = userEvent.setup();
    renderSignIn("/signin?redirect=//example.com");

    await user.click(screen.getByRole("button", { name: "Complete login" }));

    expect(navigateMock).toHaveBeenCalledWith("/dashboard", { replace: true });
  });

  it("falls back to the dashboard for a backslash redirect", async () => {
    const user = userEvent.setup();
    renderSignIn("/signin?redirect=/%5Cexample.com");

    await user.click(screen.getByRole("button", { name: "Complete login" }));

    expect(navigateMock).toHaveBeenCalledWith("/dashboard", { replace: true });
  });

  it("defaults to the dashboard when no redirect is provided", async () => {
    const user = userEvent.setup();
    renderSignIn("/signin");

    await user.click(screen.getByRole("button", { name: "Complete login" }));

    expect(navigateMock).toHaveBeenCalledWith("/dashboard", { replace: true });
  });
});
