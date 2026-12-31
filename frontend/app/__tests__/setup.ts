import "@testing-library/jest-dom";
import { server } from "./msw/server";

// Mock window.scrollY, scrollTo, and related APIs that jsdom doesn't implement
Object.defineProperty(window, "scrollY", { value: 0, writable: true });
Object.defineProperty(window, "scrollTo", { value: vi.fn(), writable: true });

// Silence console.error for known noise (React Router navigation warnings in tests)
const originalError = console.error;
beforeAll(() => {
  console.error = (...args: unknown[]) => {
    const msg = typeof args[0] === "string" ? args[0] : "";
    if (
      msg.includes("Warning: ReactDOM.render") ||
      msg.includes("Not implemented:") ||
      msg.includes("No routes matched")
    )
      return;
    originalError(...args);
  };
});
afterAll(() => {
  console.error = originalError;
});

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
