# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

_DROP = frozenset({'applet', 'math', 'noscript', 'object', 'script', 'style', 'svg', 'template', 'textarea', 'title'})
_VOID = frozenset({'br', 'hr', 'img', 'source'})
_TAGS = _VOID | frozenset({
    'a', 'audio', 'b', 'blockquote', 'code', 'div', 'em', 'figcaption', 'figure', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'i', 'iframe', 'li', 'ol', 'p', 'pre', 's', 'span', 'strong', 'table', 'tbody', 'td', 'th', 'thead', 'tr', 'u', 'ul', 'video',
})
_ATTRS = frozenset({
    'allow', 'allowfullscreen', 'alt', 'aria-label', 'class', 'colspan', 'controls', 'frameborder', 'height', 'href', 'loading',
    'loop', 'muted', 'playsinline', 'poster', 'preload', 'referrerpolicy', 'rel', 'role', 'rowspan', 'scope', 'src', 'style', 'target', 'title', 'type', 'width',
})
_URL_ATTRS = frozenset({'href', 'poster', 'src'})
_BOOL_ATTRS = frozenset({'allowfullscreen', 'controls', 'loop', 'muted', 'playsinline'})
_STYLE_PROPS = frozenset({
    'aspect-ratio', 'border', 'border-radius', 'bottom', 'height', 'left', 'margin', 'max-height', 'max-width',
    'min-height', 'min-width', 'overflow', 'padding', 'padding-bottom', 'padding-top', 'position', 'right', 'text-align', 'top', 'width',
})
_BAD_CSS = re.compile(r'(url\s*\(|expression\s*\(|javascript:|vbscript:|data:|@import|behavior|-moz-binding|[\\{}<>])', re.I)
_CTRL_WS, _CTRL = re.compile(r'[\x00-\x20\x7f]+'), re.compile(r'[\x00-\x1f\x7f]+')


def _safe_style(val: str) -> str:
    rules = []
    for d in (val or '').split(';'):
        if ':' in d:
            k, v = (x.strip() for x in d.split(':', 1))
            kl = k.lower()
            if kl in _STYLE_PROPS and v and not _BAD_CSS.search(v) and (kl != 'position' or v.lower() in ('static', 'relative', 'absolute')):
                rules.append(f'{kl}: {v}')
    return '; '.join(rules)


class _Sanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.stack: list[str] = []
        self.drop = 0

    def _tag_html(self, t: str, attrs: list[tuple[str, str | None]]) -> str:
        out: dict[str, str | None] = {}
        for rk, rv in attrs:
            k, v = (rk or '').strip().lower(), '' if rv is None else str(rv)
            if not k or k.startswith('on') or k not in _ATTRS:
                continue
            if k in _URL_ATTRS:
                p = urlsplit(_CTRL_WS.sub('', v))
                s = p.scheme.lower()
                if (s in ('http', 'https') and p.netloc) or (t == 'a' and k == 'href' and s == 'mailto' and p.path):
                    out[k] = _CTRL.sub('', v).strip()
            elif k == 'style':
                if css := _safe_style(v):
                    out[k] = css
            elif k in _BOOL_ATTRS:
                out[k] = None
            elif k != 'target' or v.strip().lower() in ('_blank', '_self'):
                out[k] = v.strip().lower() if k == 'target' else v
        if t == 'a' and out.get('target') == '_blank':
            out['rel'] = 'noopener noreferrer'
        return f"<{t}{''.join(f' {k}' if v is None else f' {k}=\"{escape(v, quote=True)}\"' for k, v in out.items())}>"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self.drop or t in _DROP:
            self.drop += 1 if t in _DROP else 0
        elif t in _TAGS:
            self.parts.append(self._tag_html(t, attrs))
            if t not in _VOID:
                self.stack.append(t)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if not self.drop and t not in _DROP and t in _TAGS:
            self.parts.append(self._tag_html(t, attrs) + ('' if t in _VOID else f'</{t}>'))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self.drop:
            self.drop -= 1 if t in _DROP else 0
        elif t in self.stack:
            while self.stack:
                top = self.stack.pop()
                self.parts.append(f'</{top}>')
                if top == t:
                    break

    def handle_data(self, data: str) -> None:
        if not self.drop and data:
            self.parts.append(escape(data, quote=False))


def sanitize_embed_html(raw_html: str) -> str:
    if not raw_html:
        return ''
    p = _Sanitizer()
    p.feed(raw_html)
    p.close()
    while p.stack:
        p.parts.append(f'</{p.stack.pop()}>')
    return ''.join(p.parts).strip()
