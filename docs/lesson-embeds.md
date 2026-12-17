# Lesson HTML Embeds

Instructors can attach rich external embeds (such as Loom videos, Figma frames, CodeSandbox playgrounds, or Google Forms) or formatted static HTML blocks to any lesson via Django Admin (**Curriculum → Lessons → HTML Embeds**).

To protect students against XSS and session/token exfiltration, all `HTMLEmbed` content goes through **both** server-side allow-list sanitization and browser-level iframe sandboxing.

## What instructors may embed

### 1. External `<iframe>` embeds (recommended)
Paste standard `https://` `<iframe>` snippets from trusted tools such as Loom, Figma, CodeSandbox, StackBlitz, YouTube, or Google Forms.

Supported `<iframe>` attributes:
* `src` (`https://` or `http://` URLs only)
* `title`, `width`, `height`, `allow`, `allowfullscreen`, `frameborder`, `loading`, `referrerpolicy`
* `style` (layout/sizing properties only: `width`, `height`, `min-width`, `max-width`, `min-height`, `max-height`, `aspect-ratio`, `border`, `border-radius`, `overflow`, `margin`, `padding`, `position: static|relative|absolute`, `top`, `left`, `right`, `bottom`, `padding-top`, `padding-bottom`, `text-align`)

> **Note:** Nested `srcdoc`, `sandbox`, `name`, and `on*` event attributes on pasted `<iframe>` tags are stripped automatically.

### 2. Safe static HTML & media
You may also embed non-scripted HTML using:
* **Structure & text:** `div`, `span`, `p`, `br`, `hr`, `h1`–`h6`, `strong`, `b`, `em`, `i`, `u`, `s`, `code`, `pre`, `blockquote`, `ul`, `ol`, `li`, `figure`, `figcaption`
* **Tables:** `table`, `thead`, `tbody`, `tr`, `th`, `td` (with `colspan`, `rowspan`, `scope`)
* **Links & media:** `a` (`https://`, `http://`, `mailto:`; `target="_blank"` automatically enforces `rel="noopener noreferrer"`), `img` (`https://`, `http://`), `video`, `audio`, `source`

## What is stripped or blocked

For security, the following are **never permitted** and are stripped on save and on API serialization:
* `<script>`, `<style>`, `<svg>`, `<math>`, `<object>`, `<embed>`, `<applet>`, `<template>`, `<noscript>`, `<form>`, `<input>`, `<button>`, `<base>`, `<meta>`, `<link>`
* Inline JavaScript event handlers (`onload`, `onerror`, `onclick`, etc.)
* `javascript:`, `data:`, `vbscript:`, `file:`, and `blob:` URLs
* Unsafe CSS (`url(...)`, `expression(...)`, `@import`, `position: fixed`)
* HTML comments

If a pasted snippet contains **only** disallowed elements (e.g. a bare `<script>` block), Django Admin will reject the form with a validation error.

## How isolation works at runtime

1. **Server-side sanitization:** `backend/curriculum/embed_sanitizer.py` (`sanitize_embed_html`) sanitizes on model `save()`, in Django Admin form validation, and on read in `HTMLEmbedSerializer`.
2. **Sandboxed `<iframe sandbox srcdoc>`:** `EmbedViewer` (`frontend/app/components/curriculum/EmbedViewer.tsx`) renders the embed inside an `<iframe sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-presentation" srcdoc="...">` **without** `allow-same-origin` or `allow-top-navigation`, and includes `<meta http-equiv="Content-Security-Policy" content="script-src 'none'; object-src 'none'; base-uri 'none';">` inside the `srcdoc` document.
3. **Result:** Embedded HTML executes in an isolated opaque (`null`) origin and cannot read parent cookies, `localStorage`, `sessionStorage`, or parent DOM.
