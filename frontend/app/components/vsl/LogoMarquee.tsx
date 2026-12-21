// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { cn } from "~/lib/utils";
import { useTheme } from "~/lib/theme";

interface Logo {
  name: string;
  logo?: string;
}

interface LogoMarqueeProps {
  logos?: Logo[];
  logosRow2?: Logo[];
  title?: string;
  speed?: number;
  className?: string;
  twoRows?: boolean;
}

// Placeholder logos. Real logos come from the CompanyLogo model via the API.
const defaultLogosRow1: Logo[] = [
  { name: "Company A", logo: "https://placehold.co/160x60?text=Company+A" },
  { name: "Company B", logo: "https://placehold.co/160x60?text=Company+B" },
  { name: "Company C", logo: "https://placehold.co/160x60?text=Company+C" },
  { name: "Company D", logo: "https://placehold.co/160x60?text=Company+D" },
  { name: "Company E", logo: "https://placehold.co/160x60?text=Company+E" },
  { name: "Company F", logo: "https://placehold.co/160x60?text=Company+F" },
];

const defaultLogosRow2: Logo[] = [
  { name: "Company G", logo: "https://placehold.co/160x60?text=Company+G" },
  { name: "Company H", logo: "https://placehold.co/160x60?text=Company+H" },
  { name: "Company I", logo: "https://placehold.co/160x60?text=Company+I" },
  { name: "Company J", logo: "https://placehold.co/160x60?text=Company+J" },
  { name: "Company K", logo: "https://placehold.co/160x60?text=Company+K" },
  { name: "Company L", logo: "https://placehold.co/160x60?text=Company+L" },
];

// Optical normalisation: every logo gets the same visual "weight" (area),
// so wide wordmarks and square icons look equally sized. Dimensions are
// clamped so nothing gets too tall or too wide, while fitting comfortably
// inside the LogoItem container (w-36 lg:w-44 h-16).
const LOGO_AREA = 2400;
const LOGO_MAX_H = 40;
const LOGO_MAX_W = 132;
const DEFAULT_LOGO_SIZE = {
  width: Math.round(LOGO_MAX_W * 0.6),
  height: Math.round(LOGO_MAX_H * 0.6),
};

export function fitLogo(naturalW: number, naturalH: number) {
  if (
    !Number.isFinite(naturalW) ||
    !Number.isFinite(naturalH) ||
    naturalW <= 0 ||
    naturalH <= 0
  ) {
    return DEFAULT_LOGO_SIZE;
  }
  const ratio = naturalW / naturalH;
  if (!Number.isFinite(ratio) || ratio <= 0) {
    return DEFAULT_LOGO_SIZE;
  }
  let w = Math.sqrt(LOGO_AREA * ratio);
  let h = w / ratio;
  if (h > LOGO_MAX_H) {
    h = LOGO_MAX_H;
    w = h * ratio;
  }
  if (w > LOGO_MAX_W) {
    w = LOGO_MAX_W;
    h = w / ratio;
  }
  return { width: Math.max(1, Math.round(w)), height: Math.max(1, Math.round(h)) };
}

// Many logo files have transparent padding around the artwork, which makes
// them look smaller than their neighbours. Crop to the visible pixels.
const TRIM_RENDER_SIZE = 480;

function trimTransparent(img: HTMLImageElement): { src: string; width: number; height: number } | null {
  const nw = img.naturalWidth;
  const nh = img.naturalHeight;
  if (!nw || !nh) return null;
  const scale = TRIM_RENDER_SIZE / Math.max(nw, nh);
  const cw = Math.max(1, Math.round(nw * scale));
  const ch = Math.max(1, Math.round(nh * scale));
  const canvas = document.createElement("canvas");
  canvas.width = cw;
  canvas.height = ch;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;
  ctx.drawImage(img, 0, 0, cw, ch);
  const { data } = ctx.getImageData(0, 0, cw, ch);
  let minX = cw, minY = ch, maxX = -1, maxY = -1;
  for (let y = 0; y < ch; y++) {
    for (let x = 0; x < cw; x++) {
      if (data[(y * cw + x) * 4 + 3] > 16) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }
  if (maxX < 0) return null;
  const w = maxX - minX + 1;
  const h = maxY - minY + 1;
  const out = document.createElement("canvas");
  out.width = w;
  out.height = h;
  out.getContext("2d")!.drawImage(canvas, minX, minY, w, h, 0, 0, w, h);
  return { src: out.toDataURL("image/png"), width: w, height: h };
}

type ProcessedLogo = { src: string; width: number; height: number };

// Module-level cache: each URL is fetched + cropped once, no matter how many
// times (or in how many rows) it renders.
const logoCache = new Map<string, Promise<ProcessedLogo>>();

function loadImage(url: string, cors: boolean): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    if (cors) img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = url;
  });
}

function processLogo(url: string): Promise<ProcessedLogo> {
  let cached = logoCache.get(url);
  if (!cached) {
    cached = (async () => {
      // CORS-enabled load lets us read pixels to crop padding; if the host
      // doesn't allow it, fall back to the uncropped image.
      try {
        const trimmed = trimTransparent(await loadImage(url, true));
        if (trimmed) return trimmed;
      } catch {
        /* fall through to plain load */
      }
      const plain = await loadImage(url, false);
      // SVGs without intrinsic size can report 0; fall back to a wide ratio
      return { src: url, width: plain.naturalWidth || 3, height: plain.naturalHeight || 1 };
    })();
    logoCache.set(url, cached);
    cached.catch(() => logoCache.delete(url));
  }
  return cached;
}

function LogoImage({ logo }: { logo: Logo }) {
  const [state, setState] = useState<ProcessedLogo | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setState(null);
    setFailed(false);
    if (!logo.logo) return;
    let cancelled = false;
    processLogo(logo.logo).then(
      (r) => !cancelled && setState(r),
      () => !cancelled && setFailed(true),
    );
    return () => {
      cancelled = true;
    };
  }, [logo.logo]);

  if (!logo.logo || failed) {
    return (
      <span className="text-gray-400 text-sm font-bold whitespace-nowrap">
        {logo.name}
      </span>
    );
  }

  const size = state ? fitLogo(state.width, state.height) : null;

  return (
    <img
      src={state?.src}
      alt={logo.name}
      draggable={false}
      className={cn(
        "object-contain transition-opacity duration-500",
        state ? "opacity-70 group-hover:opacity-100" : "opacity-0",
      )}
      style={{
        filter: "invert(1) grayscale(1) brightness(1.5)",
        width: size?.width ?? DEFAULT_LOGO_SIZE.width,
        height: size?.height ?? DEFAULT_LOGO_SIZE.height,
      }}
    />
  );
}

function LogoItem({ logo }: { logo: Logo }) {
  return (
    <div className="flex-shrink-0 w-36 lg:w-44 h-16 flex items-center justify-center group">
      <LogoImage logo={logo} />
    </div>
  );
}

// Each half of the track must be wider than the widest viewport, otherwise a
// gap shows at the right edge as the strip scrolls. Repeat short lists to fill.
const MIN_ITEMS_PER_SET = 14;
// Seconds of scroll per logo at speed=25 (keeps px/s constant for any list size).
const SECONDS_PER_LOGO_BASE = 25 / 12;

function MarqueeRow({
  logos,
  speed,
  reverse = false,
  rowKey,
}: {
  logos: Logo[];
  speed: number;
  reverse?: boolean;
  rowKey: string;
}) {
  if (logos.length === 0) return null;
  const repeats = Math.ceil(MIN_ITEMS_PER_SET / logos.length);
  const set = Array.from({ length: repeats }, () => logos).flat();
  const duration = set.length * SECONDS_PER_LOGO_BASE * (speed / 25);

  return (
    <div className="logo-marquee-mask relative overflow-hidden">
      <div
        className="logo-marquee-track flex items-center w-max"
        style={{
          animationDuration: `${duration}s`,
          animationDirection: reverse ? "reverse" : "normal",
        }}
      >
        {[0, 1].map((copy) => (
          <div
            key={copy}
            className="logo-marquee-set flex items-center shrink-0"
            // The second copy exists only to make the loop seamless
            aria-hidden={copy === 1 || undefined}
          >
            {set.map((logo, i) => (
              <LogoItem key={`${rowKey}-${copy}-${i}`} logo={logo} />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export function LogoMarquee({
  logos,
  logosRow2,
  title = "Our alumni work at",
  speed = 25,
  className,
  twoRows = true,
}: LogoMarqueeProps) {
  const { colorMode } = useTheme();
  const isLight = colorMode === 'light';

  const all = logos ?? [...defaultLogosRow1, ...defaultLogosRow2];
  let row1 = all;
  let row2: Logo[] = [];
  if (twoRows) {
    if (logosRow2) {
      row2 = logosRow2;
    } else if (all.length > 1) {
      // Split one list across both rows so no company is shown twice
      const mid = Math.ceil(all.length / 2);
      row1 = all.slice(0, mid);
      row2 = all.slice(mid);
    }
  }

  return (
    <div className={cn("logo-marquee py-8 bg-black/40 overflow-hidden", className)}>
      {title && (
        <p className={`text-center text-sm font-medium mb-6 ${isLight ? 'text-gray-200' : 'text-gray-400'}`}>
          {title}
        </p>
      )}

      <div className="space-y-4">
        <MarqueeRow logos={row1} speed={speed} rowKey="row1" />
        {/* Row 2 scrolls the opposite way */}
        <MarqueeRow logos={row2} speed={speed} reverse rowKey="row2" />
      </div>
    </div>
  );
}

// Static grid version for server rendering
export function LogoGrid({
  logos = [...defaultLogosRow1, ...defaultLogosRow2],
  title = "Our alumni work at",
  className,
}: Omit<LogoMarqueeProps, "speed" | "twoRows" | "logosRow2">) {
  return (
    <div className={cn("py-8 bg-black/40", className)}>
      {title && (
        <p className="text-center text-gray-400 text-sm font-medium mb-6">
          {title}
        </p>
      )}

      <div className="max-w-6xl mx-auto px-4">
        <div className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4 md:gap-x-12">
          {logos.map((logo, index) => (
            <LogoItem key={`${logo.name}-${index}`} logo={logo} />
          ))}
        </div>
      </div>
    </div>
  );
}
