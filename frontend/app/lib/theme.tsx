// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { createContext, useContext, useState, useEffect, type ReactNode } from "react";
import { AnalyticsEvent, track } from "~/lib/analytics";

export type ThemePreset = "rose" | "red-500" | "red-600" | "crimson";
export type ColorMode = "dark" | "light";

export interface ThemeColors {
  primary: string;
  primaryHover: string;
  primaryLight: string;
}

export const themePresets: Record<ThemePreset, ThemeColors> = {
  rose: {
    primary: "#f43f5e",
    primaryHover: "#e11d48",
    primaryLight: "#ffe4e6",
  },
  "red-500": {
    primary: "#ef4444",
    primaryHover: "#dc2626",
    primaryLight: "#fee2e2",
  },
  "red-600": {
    primary: "#dc2626",
    primaryHover: "#b91c1c",
    primaryLight: "#fecaca",
  },
  crimson: {
    primary: "#dc143c",
    primaryHover: "#b91c1c",
    primaryLight: "#fecdd3",
  },
};

interface ThemeContextValue {
  theme: ThemePreset;
  setTheme: (theme: ThemePreset) => void;
  colors: ThemeColors;
  colorMode: ColorMode;
  toggleColorMode: () => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

const STORAGE_KEY = "algoquest-theme";
const COLOR_MODE_KEY = "algoquest-color-mode";

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<ThemePreset>("red-500");
  const [colorMode, setColorMode] = useState<ColorMode>("dark");

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY) as ThemePreset | null;
    if (stored && themePresets[stored]) {
      setThemeState(stored);
    }

    const storedMode = localStorage.getItem(COLOR_MODE_KEY) as ColorMode | null;
    if (storedMode === "light" || storedMode === "dark") {
      setColorMode(storedMode);
    }
  }, []);

  // Only user choices are saved. Writing from these effects would store the
  // defaults on mount, before the stored values are applied.
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.setAttribute("data-color-mode", colorMode);
  }, [colorMode]);

  const setTheme = (newTheme: ThemePreset) => {
    track(AnalyticsEvent.THEME_CHANGED, { kind: "preset", value: newTheme });
    localStorage.setItem(STORAGE_KEY, newTheme);
    setThemeState(newTheme);
  };

  const toggleColorMode = () => {
    const next = colorMode === "dark" ? "light" : "dark";
    track(AnalyticsEvent.THEME_CHANGED, { kind: "color_mode", value: next });
    localStorage.setItem(COLOR_MODE_KEY, next);
    setColorMode(next);
  };

  return (
    <ThemeContext.Provider value={{ theme, setTheme, colors: themePresets[theme], colorMode, toggleColorMode }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return context;
}
