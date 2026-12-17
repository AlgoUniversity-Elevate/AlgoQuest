// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { CurriculumEmbed } from "~/lib/api";

/**
 * Strict sandbox flags for lesson HTML embeds.
 *
 * Intentionally omits `allow-same-origin` and `allow-top-navigation` so the
 * `srcdoc` frame executes in an opaque (null) origin and cannot read parent
 * cookies, `localStorage`, `sessionStorage`, or DOM.
 */
export const EMBED_SANDBOX_FLAGS =
  "allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-presentation";

const DISALLOWED_TAGS = new Set([
  "applet",
  "base",
  "button",
  "embed",
  "form",
  "frame",
  "frameset",
  "input",
  "link",
  "math",
  "meta",
  "noscript",
  "object",
  "script",
  "style",
  "svg",
  "template",
  "textarea",
  "title",
]);

const URL_ATTRS = new Set(["href", "poster", "src"]);
const STRIPPED_IFRAME_ATTRS = new Set(["name", "sandbox", "srcdoc"]);

function isSafeEmbedUrl(rawUrl: string, allowMailto: boolean): boolean {
  const cleaned = rawUrl.replace(/[\u0000-\u0020\u007f]+/g, "");
  if (!cleaned) return false;
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === "https:" || parsed.protocol === "http:") {
      return Boolean(parsed.host);
    }
    if (allowMailto && parsed.protocol === "mailto:") {
      return Boolean(parsed.pathname);
    }
    return false;
  } catch {
    return false;
  }
}

/**
 * Client-side defense-in-depth sanitizer run before placing HTML into `srcDoc`.
 * Primary allow-list sanitization happens on the backend.
 */
export function sanitizeClientEmbedHtml(rawHtml: string): string {
  if (!rawHtml) return "";
  if (typeof DOMParser === "undefined") {
    return rawHtml
      .replace(/<script\b[\s\S]*?<\/script>/gi, "")
      .replace(/\son[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, "");
  }

  const doc = new DOMParser().parseFromString(rawHtml, "text/html");
  const elements = Array.from(doc.body.querySelectorAll("*"));

  for (const el of elements) {
    const tag = el.tagName.toLowerCase();
    if (DISALLOWED_TAGS.has(tag)) {
      el.remove();
      continue;
    }

    for (const attr of Array.from(el.attributes)) {
      const name = attr.name.toLowerCase();
      if (name.startsWith("on")) {
        el.removeAttribute(attr.name);
        continue;
      }
      if (tag === "iframe" && STRIPPED_IFRAME_ATTRS.has(name)) {
        el.removeAttribute(attr.name);
        continue;
      }
      if (URL_ATTRS.has(name)) {
        const allowMailto = tag === "a" && name === "href";
        if (!isSafeEmbedUrl(attr.value, allowMailto)) {
          el.removeAttribute(attr.name);
        }
      }
    }

    if (tag === "a" && el.getAttribute("target") === "_blank") {
      el.setAttribute("rel", "noopener noreferrer");
    }
  }

  return doc.body.innerHTML;
}

/**
 * Wraps sanitized embed HTML in an isolated HTML5 document with a strict
 * Content-Security-Policy (`script-src 'none'`) for the `srcdoc` frame itself.
 * Nested third-party `<iframe src="https://...">` embeds remain functional.
 */
export function buildSandboxedEmbedDoc(
  embedHtml: string,
  colorMode: "dark" | "light" = "dark"
): string {
  const safeBody = sanitizeClientEmbedHtml(embedHtml);
  const textColor = colorMode === "light" ? "#09090b" : "#fafafa";

  return [
    "<!DOCTYPE html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    '<meta http-equiv="Content-Security-Policy" content="script-src \'none\'; object-src \'none\'; base-uri \'none\';">',
    `<style>*,*::before,*::after{box-sizing:border-box}html,body{margin:0;padding:0;background:transparent;color:${textColor};font-family:system-ui,-apple-system,sans-serif;line-height:1.5}iframe{width:100%;min-height:420px;border:0;border-radius:0.5rem;display:block}img,video{max-width:100%;height:auto}a{color:#ef4444}</style>`,
    "</head>",
    `<body>${safeBody}</body>`,
    "</html>",
  ].join("");
}

export function EmbedViewer({ embeds }: { embeds: CurriculumEmbed[] }) {
  if (embeds.length === 0) return null;

  const colorMode =
    typeof document !== "undefined" &&
    document.documentElement.getAttribute("data-color-mode") === "light"
      ? "light"
      : "dark";

  return (
    <div className="space-y-6">
      {embeds.map((embed) => (
        <div key={embed.id}>
          {embed.title && (
            <p className="text-sm font-medium text-foreground mb-2">
              {embed.title}
            </p>
          )}
          <iframe
            title={embed.title || `Lesson embed ${embed.id}`}
            sandbox={EMBED_SANDBOX_FLAGS}
            srcDoc={buildSandboxedEmbedDoc(embed.embedHtml, colorMode)}
            referrerPolicy="no-referrer"
            loading="lazy"
            className="w-full min-h-[420px] border-0 rounded-lg bg-surface-2"
          />
        </div>
      ))}
    </div>
  );
}
