// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { cn } from "~/lib/utils";

// Trimmed, transparent artwork (aspect ratio 1333:343). "on-dark" is the
// light-coloured mark for dark surfaces; "on-light" is the dark-coloured mark.
const LOGO_WIDTH = 1333;
const LOGO_HEIGHT = 343;

// The artwork includes the "Backed by Y Combinator" tagline, so it needs real
// height to stay legible — don't go below `inline`.
const SIZES = {
  /** Site headers / navbars */
  nav: "h-10 md:h-11",
  /** Footer brand block */
  footer: "h-12 md:h-14",
  /** Sign-in, sign-up, password flows */
  auth: "h-14 md:h-16",
  /** Small in-content mention */
  inline: "h-8",
} as const;

export interface BrandLogoProps {
  size?: keyof typeof SIZES;
  /**
   * "auto" follows the colour mode. Use "dark" for surfaces that are always
   * dark regardless of theme (e.g. a hard-coded dark header).
   */
  surface?: "auto" | "dark";
  className?: string;
}

export function BrandLogo({ size = "nav", surface = "auto", className }: BrandLogoProps) {
  const base = cn("w-auto max-w-full object-contain select-none", SIZES[size], className);
  const common = {
    width: LOGO_WIDTH,
    height: LOGO_HEIGHT,
    draggable: false,
    decoding: "async" as const,
  };

  if (surface === "dark") {
    return <img src="/brand-logo-dark.png" alt="AlgoUniversity" {...common} className={base} />;
  }

  return (
    <>
      <img src="/brand-logo-dark.png" alt="AlgoUniversity" {...common} className={cn(base, "brand-logo--on-dark")} />
      {/* Lazy + display:none in dark mode means this only downloads in light mode */}
      <img
        src="/brand-logo-light.png"
        alt=""
        aria-hidden="true"
        {...common}
        loading="lazy"
        className={cn(base, "brand-logo--on-light")}
      />
    </>
  );
}
