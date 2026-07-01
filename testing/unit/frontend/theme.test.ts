import { describe, it, expect } from "vitest";
import { themePresets } from "../../../frontend/app/lib/theme";

describe("Theme Presets configuration", () => {
  it("should define all required theme keys", () => {
    // Verify all key presets exist in the export dictionary
    expect(themePresets).toHaveProperty("rose");
    expect(themePresets).toHaveProperty("red-500");
    expect(themePresets).toHaveProperty("red-600");
    expect(themePresets).toHaveProperty("crimson");
  });

  it("should contain valid hexadecimal color codes for styling properties", () => {
    const keys = ["rose", "red-500", "red-600", "crimson"] as const;

    for (const key of keys) {
      const preset = themePresets[key];

      // Verify hex colors format pattern matches #xxxxxx
      expect(preset.primary).toMatch(/^#[a-f0-9]{6}$/i);
      expect(preset.primaryHover).toMatch(/^#[a-f0-9]{6}$/i);
      expect(preset.primaryLight).toMatch(/^#[a-f0-9]{6}$/i);
    }
  });

  it("should possess unique colors between hover and main states to ensure visual contrast", () => {
    const keys = ["rose", "red-500", "red-600", "crimson"] as const;

    for (const key of keys) {
      const preset = themePresets[key];

      // Primary color should be different from hover/light colors to allow interaction highlights
      expect(preset.primary).not.toBe(preset.primaryHover);
      expect(preset.primary).not.toBe(preset.primaryLight);
    }
  });
});
