# Lesson HTML Embeds

Instructors can attach external embeds (Loom, Figma, CodeSandbox, Google Forms, YouTube) or static HTML to any lesson in Django Admin (**Curriculum → Lessons → HTML Embeds**).

## Allowed Content
- **`<iframe>` embeds:** `src` (`https://` or `http://`), `title`, `width`, `height`, `allow`, `allowfullscreen`, `frameborder`, `loading`, `referrerpolicy`, and sizing `style` (`width`, `height`, `min/max-*`, `aspect-ratio`, `border`, `border-radius`, `overflow`, `margin`, `padding`, `position: static|relative|absolute`, `top`/`left`/`right`/`bottom`, `text-align`). Nested `srcdoc`, `sandbox`, `name`, and `on*` attributes are stripped.
- **Static HTML & media:** `div`, `span`, `p`, `br`, `hr`, `h1`–`h6`, `strong`, `b`, `em`, `i`, `u`, `s`, `code`, `pre`, `blockquote`, `ul`, `ol`, `li`, `figure`, `figcaption`, `table`/`thead`/`tbody`/`tr`/`th`/`td`, `a` (`https://`, `http://`, `mailto:`; `target="_blank"` enforces `rel="noopener noreferrer"`), `img`, `video`, `audio`, `source`.

## Blocked Content & Isolation
- Disallowed tags (`<script>`, `<style>`, `<svg>`, `<math>`, `<object>`, `<embed>`, `<applet>`, `<template>`, `<noscript>`, `<form>`, `<input>`, `<button>`, `<base>`, `<meta>`, `<link>`), `on*` event handlers, `javascript:`/`data:`/`vbscript:`/`file:`/`blob:` URLs, unsafe CSS (`url(...)`, `expression(...)`, `@import`, `position: fixed`, `\`), and HTML comments are stripped. Admin rejects embeds that contain only disallowed elements.
- **Server-side:** `backend/curriculum/embed_sanitizer.py` (`sanitize_embed_html`) sanitizes on `HTMLEmbed.save()`, admin form validation, and `HTMLEmbedSerializer` read.
- **Client-side:** `frontend/app/components/curriculum/EmbedViewer.tsx` renders inside `<iframe sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-presentation" srcdoc="...">` (without `allow-same-origin` or `allow-top-navigation`) and `<meta http-equiv="Content-Security-Policy" content="script-src 'none'; object-src 'none'; base-uri 'none';">`, isolating embeds in an opaque origin with no access to parent cookies or storage.
