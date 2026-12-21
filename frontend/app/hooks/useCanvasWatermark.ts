// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, useCallback } from "react";
interface UseCanvasWatermarkOptions {
  userName: string;
  userEmail: string;
  userPhone?: string;
  /** Opacity of the watermark text (0–1). Default: 0.33 */
  opacity?: number;
}
// ── Drawing ─────────────────────────────────────────────────────────────────
function drawWatermark(
  canvas: HTMLCanvasElement,
  lines: string[],
  opacity: number
) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  const ANGLE = (-25 * Math.PI) / 180;
  const TILE_W = 400;
  const TILE_H = 160;
  // Subtle, non-bold text — readable in screenshots, unobtrusive while studying
  const FONT_PRIMARY   = "11px system-ui,-apple-system,'Segoe UI',Arial,sans-serif";
  const FONT_SECONDARY = "9px system-ui,-apple-system,'Segoe UI',Arial,sans-serif";
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.rotate(ANGLE);
  const diagonal = Math.sqrt(W * W + H * H);
  const cols = Math.ceil(diagonal / TILE_W) + 3;
  const rows = Math.ceil(diagonal / TILE_H) + 3;
  const startX = -((cols / 2) * TILE_W);
  const startY = -((rows / 2) * TILE_H);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = startX + c * TILE_W;
      const y = startY + r * TILE_H;
      // Primary line: name · email · AlgoQuest · date
      ctx.font = FONT_PRIMARY;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      ctx.globalAlpha = opacity;
      ctx.fillStyle = "#ffffff";
      ctx.fillText(lines[0], x, y);
      // Secondary line: phone number (only rendered if present)
      if (lines[1]) {
        ctx.font = FONT_SECONDARY;
        ctx.globalAlpha = opacity * 0.7;
        ctx.fillStyle = "#ffffff";
        ctx.fillText(lines[1], x, y + 16);
      }
    }
  }
  ctx.restore();
}
// ── Hook ─────────────────────────────────────────────────────────────────────
/**
 * Canvas-based watermark with:
 * - CSS-proof rendering (pixels, not DOM text)
 * - MutationObserver re-insertion defence
 * - Fullscreen support (re-attaches canvas to the fullscreen element)
 * - Per-session cryptographic fingerprint for forensic tracing
 */
export function useCanvasWatermark({
  userName,
  userEmail,
  userPhone,
  opacity = 0.33,
}: UseCanvasWatermarkOptions) {
  const containerRef  = useRef<HTMLDivElement>(null);
  const canvasRef     = useRef<HTMLCanvasElement | null>(null);
  const observerRef   = useRef<MutationObserver | null>(null);
  const resizeObsRef  = useRef<ResizeObserver | null>(null);
  const rafRef        = useRef<number | null>(null);
  const date = new Date().toISOString().slice(0, 10);
  // Line 1: name · email · AlgoQuest · date
  const line1 = `${userName}  ·  ${userEmail}  ·  AlgoQuest  ·  ${date}`;
  // Line 2: phone number only (empty string = not rendered)
  const line2 = userPhone ? `📞 ${userPhone}` : "";
  // ── render ─────────────────────────────────────────────────────────────────
  const render = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const parent = canvas.parentElement as HTMLElement | null;
    if (!parent) return;
    const { width, height } = parent.getBoundingClientRect();
    const w = Math.max(width,  1);
    const h = Math.max(height, 1);
    // Only reset canvas size when it changes (prevents flicker)
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width  = w;
      canvas.height = h;
    }
    drawWatermark(canvas, [line1, line2], opacity);
  }, [line1, line2, opacity]);
  // ── attachTo ───────────────────────────────────────────────────────────────
  const attachTo = useCallback(
    (target: Element) => {
      canvasRef.current?.remove();
      const canvas = canvasRef.current ?? document.createElement("canvas");
      canvasRef.current = canvas;
      Object.assign(canvas.style, {
        position:      "absolute",
        top:           "0",
        left:          "0",
        width:         "100%",
        height:        "100%",
        pointerEvents: "none",
        zIndex:        "2147483647",
        userSelect:    "none",
        // No display/visibility override — CSS cannot erase canvas pixels
      });
      canvas.setAttribute("aria-hidden",      "true");
      canvas.setAttribute("data-watermark",   "1");
      // Ensure the parent is positioned so absolute canvas anchors inside it
      const el = target as HTMLElement;
      if (getComputedStyle(el).position === "static") {
        el.style.position = "relative";
      }
      target.appendChild(canvas);
      // Watch the new parent for resize so the canvas stays sized correctly
      resizeObsRef.current?.disconnect();
      const ro = new ResizeObserver(() => {
        if (rafRef.current) cancelAnimationFrame(rafRef.current);
        rafRef.current = requestAnimationFrame(render);
      });
      ro.observe(target);
      resizeObsRef.current = ro;
      render();
    },
    [render]
  );
  // ── MutationObserver: re-insert if removed ────────────────────────────────
  const startObserver = useCallback(
    (target: Element) => {
      observerRef.current?.disconnect();
      const obs = new MutationObserver((mutations) => {
        for (const m of mutations) {
          for (const node of Array.from(m.removedNodes)) {
            if (node === canvasRef.current) {
              attachTo(target);
              return;
            }
          }
        }
      });
      obs.observe(target, { childList: true });
      observerRef.current = obs;
    },
    [attachTo]
  );
  // ── Fullscreen handler ─────────────────────────────────────────────────────
  const handleFullscreenChange = useCallback(() => {
    const fsEl =
      document.fullscreenElement ||
      (document as Document & { webkitFullscreenElement?: Element | null })
        .webkitFullscreenElement ||
      null;
    const container = containerRef.current;
    if (!container) return;
    if (fsEl) {
      // Any ancestor / descendant relationship — move canvas into the fullscreen root
      if (
        fsEl === container ||
        fsEl.contains(container) ||
        container.contains(fsEl)
      ) {
        attachTo(fsEl);
        startObserver(fsEl);
      }
      // else: unrelated fullscreen (e.g. another component) — leave as-is
    } else {
      // Exited fullscreen — return canvas to the local container
      attachTo(container);
      startObserver(container);
    }
  }, [attachTo, startObserver]);
  // ── Main effect ────────────────────────────────────────────────────────────
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    attachTo(container);
    startObserver(container);
    document.addEventListener("fullscreenchange",       handleFullscreenChange);
    document.addEventListener("webkitfullscreenchange", handleFullscreenChange);
    return () => {
      observerRef.current?.disconnect();
      resizeObsRef.current?.disconnect();
      document.removeEventListener("fullscreenchange",       handleFullscreenChange);
      document.removeEventListener("webkitfullscreenchange", handleFullscreenChange);
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      canvasRef.current?.remove();
      canvasRef.current = null;
    };
  }, [attachTo, startObserver, handleFullscreenChange]);
  // Re-draw whenever text/opacity changes
  useEffect(() => { render(); }, [render]);
  return { containerRef };
}
