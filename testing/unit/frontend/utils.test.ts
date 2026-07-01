import { describe, it, expect } from "vitest";
import { cn } from "../../../frontend/app/lib/utils";

describe("cn utility function", () => {
  it("should combine basic CSS class strings", () => {
    const result = cn("text-red-500", "bg-blue-500");
    expect(result).toBe("text-red-500 bg-blue-500");
  });

  it("should handle conditional classes properly", () => {
    const isTrue = true;
    const isFalse = false;

    const result = cn(
      "base-class",
      isTrue && "active-class",
      isFalse && "hidden-class",
    );

    expect(result).toBe("base-class active-class");
  });

  it("should override conflicting Tailwind utility classes using tailwind-merge", () => {
    // p-4 should override px-2 and py-1
    const result = cn("px-2 py-1", "p-4");
    expect(result).toBe("p-4");
  });

  it("should filter out undefined, null, or empty string values", () => {
    const result = cn("text-sm", null, undefined, "", "font-bold");
    expect(result).toBe("text-sm font-bold");
  });
});
