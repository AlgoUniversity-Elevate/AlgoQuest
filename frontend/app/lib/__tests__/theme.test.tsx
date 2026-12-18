import { StrictMode } from "react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider, useTheme } from "~/lib/theme";

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { THEME_CHANGED: "theme_changed" },
  track: vi.fn(),
}));

function ThemeConsumer() {
  const { theme, colorMode, toggleColorMode, setTheme } = useTheme();
  return (
    <div>
      <span data-testid="theme">{theme}</span>
      <span data-testid="mode">{colorMode}</span>
      <button onClick={toggleColorMode}>Toggle Mode</button>
      <button onClick={() => setTheme("rose")}>Set Rose</button>
    </div>
  );
}

describe("ThemeProvider / useTheme", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    document.documentElement.removeAttribute("data-color-mode");
  });
  afterEach(() => {
    localStorage.clear();
  });

  it("renders with default theme red-500 and dark mode", () => {
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    expect(screen.getByTestId("theme").textContent).toBe("red-500");
    expect(screen.getByTestId("mode").textContent).toBe("dark");
  });

  it("toggles color mode between dark and light", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    expect(screen.getByTestId("mode").textContent).toBe("dark");
    await user.click(screen.getByRole("button", { name: "Toggle Mode" }));
    expect(screen.getByTestId("mode").textContent).toBe("light");
    await user.click(screen.getByRole("button", { name: "Toggle Mode" }));
    expect(screen.getByTestId("mode").textContent).toBe("dark");
  });

  it("sets data-color-mode attribute on documentElement", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    await user.click(screen.getByRole("button", { name: "Toggle Mode" }));
    expect(document.documentElement.getAttribute("data-color-mode")).toBe("light");
  });

  it("persists color mode to localStorage", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    await user.click(screen.getByRole("button", { name: "Toggle Mode" }));
    expect(localStorage.getItem("algoquest-color-mode")).toBe("light");
  });

  it("sets theme via setTheme", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    await user.click(screen.getByRole("button", { name: "Set Rose" }));
    expect(screen.getByTestId("theme").textContent).toBe("rose");
  });

  it("persists theme to localStorage", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    await user.click(screen.getByRole("button", { name: "Set Rose" }));
    expect(localStorage.getItem("algoquest-theme")).toBe("rose");
  });

  it("sets data-theme attribute on documentElement", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    await user.click(screen.getByRole("button", { name: "Set Rose" }));
    expect(document.documentElement.getAttribute("data-theme")).toBe("rose");
  });

  it("reads stored theme from localStorage on mount", () => {
    localStorage.setItem("algoquest-theme", "crimson");
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    // After the effect runs (synchronous in test environment):
    expect(screen.getByTestId("theme").textContent).toBe("crimson");
  });

  it("reads stored color mode from localStorage on mount", () => {
    localStorage.setItem("algoquest-color-mode", "light");
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );
    expect(screen.getByTestId("mode").textContent).toBe("light");
  });

  it("keeps the stored theme and color mode under StrictMode", () => {
    // StrictMode runs effects twice on mount, as the dev server does.
    localStorage.setItem("algoquest-theme", "crimson");
    localStorage.setItem("algoquest-color-mode", "light");
    render(
      <StrictMode>
        <ThemeProvider>
          <ThemeConsumer />
        </ThemeProvider>
      </StrictMode>
    );
    expect(screen.getByTestId("theme").textContent).toBe("crimson");
    expect(screen.getByTestId("mode").textContent).toBe("light");
    expect(localStorage.getItem("algoquest-theme")).toBe("crimson");
    expect(localStorage.getItem("algoquest-color-mode")).toBe("light");
    expect(document.documentElement.getAttribute("data-color-mode")).toBe("light");
  });

  it("throws when useTheme is used outside ThemeProvider", () => {
    const original = console.error;
    console.error = vi.fn();
    expect(() => render(<ThemeConsumer />)).toThrow(
      "useTheme must be used within a ThemeProvider"
    );
    console.error = original;
  });
});
