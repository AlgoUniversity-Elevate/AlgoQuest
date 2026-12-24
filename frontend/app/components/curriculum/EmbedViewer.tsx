// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { CurriculumEmbed } from "~/lib/api";

// Omits allow-same-origin and allow-top-navigation so srcdoc runs in an opaque origin.
export const EMBED_SANDBOX_FLAGS =
  "allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-presentation";

export function EmbedViewer({ embeds }: { embeds: CurriculumEmbed[] }) {
  const valid = embeds.filter((e) => e.embedHtml?.trim());
  if (!valid.length) return null;
  const color = typeof document !== "undefined" && document.documentElement.getAttribute("data-color-mode") === "light" ? "#09090b" : "#fafafa";
  return (
    <div className="space-y-6">
      {valid.map((e) => (
        <div key={e.id}>
          {e.title && <p className="text-sm font-medium text-foreground mb-2">{e.title}</p>}
          <iframe
            title={e.title || `Lesson embed ${e.id}`}
            sandbox={EMBED_SANDBOX_FLAGS}
            referrerPolicy="no-referrer"
            loading="lazy"
            className="w-full min-h-[420px] border-0 rounded-lg bg-surface-2"
            srcDoc={`<!DOCTYPE html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="script-src 'none'; object-src 'none'; base-uri 'none';"><style>*,*::before,*::after{box-sizing:border-box}html,body{margin:0;padding:0;background:transparent;color:${color};font-family:system-ui,sans-serif}iframe{width:100%;min-height:420px;border:0;border-radius:.5rem;display:block}img,video{max-width:100%;height:auto}a{color:#ef4444}</style></head><body>${e.embedHtml}</body></html>`}
          />
        </div>
      ))}
    </div>
  );
}
