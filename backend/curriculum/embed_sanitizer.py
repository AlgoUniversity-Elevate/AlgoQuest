# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Allow-list HTML sanitizer for lesson HTMLEmbed snippets."""

from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

# Tags stripped along with all of their inner content.
_DROP_WITH_CONTENT_TAGS = frozenset({
    'applet',
    'math',
    'noscript',
    'object',
    'script',
    'style',
    'svg',
    'template',
    'textarea',
    'title',
})

_VOID_TAGS = frozenset({'br', 'hr', 'img', 'source'})

_ALLOWED_TAGS = _VOID_TAGS | frozenset({
    'a',
    'audio',
    'b',
    'blockquote',
    'code',
    'div',
    'em',
    'figcaption',
    'figure',
    'h1',
    'h2',
    'h3',
    'h4',
    'h5',
    'h6',
    'i',
    'iframe',
    'li',
    'ol',
    'p',
    'pre',
    's',
    'span',
    'strong',
    'table',
    'tbody',
    'td',
    'th',
    'thead',
    'tr',
    'u',
    'ul',
    'video',
})

_GLOBAL_ATTRS = frozenset({'aria-label', 'class', 'role', 'title'})

_TAG_ATTRS = {
    'a': frozenset({'href', 'rel', 'style', 'target'}),
    'audio': frozenset({'controls', 'loop', 'muted', 'preload', 'src', 'style'}),
    'div': frozenset({'style'}),
    'figure': frozenset({'style'}),
    'iframe': frozenset({
        'allow',
        'allowfullscreen',
        'frameborder',
        'height',
        'loading',
        'referrerpolicy',
        'src',
        'style',
        'width',
    }),
    'img': frozenset({'alt', 'height', 'loading', 'src', 'style', 'width'}),
    'p': frozenset({'style'}),
    'source': frozenset({'src', 'type'}),
    'span': frozenset({'style'}),
    'table': frozenset({'style'}),
    'td': frozenset({'colspan', 'rowspan'}),
    'th': frozenset({'colspan', 'rowspan', 'scope'}),
    'video': frozenset({
        'controls',
        'height',
        'loop',
        'muted',
        'playsinline',
        'poster',
        'preload',
        'src',
        'style',
        'width',
    }),
}

_URL_ATTRS = frozenset({'href', 'poster', 'src'})
_BOOLEAN_ATTRS = frozenset({'allowfullscreen', 'controls', 'loop', 'muted', 'playsinline'})

_ALLOWED_STYLE_PROPS = frozenset({
    'aspect-ratio',
    'border',
    'border-radius',
    'bottom',
    'height',
    'left',
    'margin',
    'max-height',
    'max-width',
    'min-height',
    'min-width',
    'overflow',
    'padding',
    'padding-bottom',
    'padding-top',
    'position',
    'right',
    'text-align',
    'top',
    'width',
})

_UNSAFE_STYLE_RE = re.compile(
    r'(url\s*\(|expression\s*\(|javascript:|vbscript:|data:|@import|behavior|-moz-binding|[\\{}<>])',
    re.IGNORECASE,
)
_CTRL_WS_RE = re.compile(r'[\x00-\x20\x7f]+')
_CTRL_RE = re.compile(r'[\x00-\x1f\x7f]+')


def _is_safe_url(value: str, *, allow_mailto: bool = False) -> bool:
    cleaned = _CTRL_WS_RE.sub('', value or '')
    if not cleaned:
        return False
    parsed = urlsplit(cleaned)
    scheme = parsed.scheme.lower()
    if scheme in ('https', 'http'):
        return bool(parsed.netloc)
    if allow_mailto and scheme == 'mailto':
        return bool(parsed.path)
    return False


def _sanitize_style(value: str) -> str:
    safe_rules: list[str] = []
    for declaration in (value or '').split(';'):
        if ':' not in declaration:
            continue
        prop, val = declaration.split(':', 1)
        prop = prop.strip().lower()
        val = val.strip()
        if prop not in _ALLOWED_STYLE_PROPS or not val:
            continue
        if _UNSAFE_STYLE_RE.search(val):
            continue
        if prop == 'position' and val.lower() not in ('static', 'relative', 'absolute'):
            continue
        safe_rules.append(f'{prop}: {val}')
    return '; '.join(safe_rules)


def _sanitize_attrs(tag: str, attrs: list[tuple[str, str | None]]) -> list[tuple[str, str | None]]:
    allowed_for_tag = _GLOBAL_ATTRS | _TAG_ATTRS.get(tag, frozenset())
    cleaned: dict[str, str | None] = {}

    for raw_name, raw_val in attrs:
        if not raw_name:
            continue
        name = raw_name.strip().lower()
        if name.startswith('on') or name not in allowed_for_tag:
            continue

        val = '' if raw_val is None else str(raw_val)

        if name in _URL_ATTRS:
            if not _is_safe_url(val, allow_mailto=(tag == 'a' and name == 'href')):
                continue
            cleaned[name] = _CTRL_RE.sub('', val).strip()
        elif name == 'style':
            safe_style = _sanitize_style(val)
            if safe_style:
                cleaned[name] = safe_style
        elif name in _BOOLEAN_ATTRS:
            cleaned[name] = None
        elif name == 'loading':
            if val.strip().lower() in ('lazy', 'eager'):
                cleaned[name] = val.strip().lower()
        elif name == 'target':
            if val.strip().lower() in ('_blank', '_self'):
                cleaned[name] = val.strip().lower()
        elif name == 'referrerpolicy':
            if val.strip().lower() in (
                'no-referrer',
                'no-referrer-when-downgrade',
                'origin',
                'strict-origin',
                'strict-origin-when-cross-origin',
            ):
                cleaned[name] = val.strip().lower()
        else:
            cleaned[name] = val

    if tag == 'a' and cleaned.get('target') == '_blank':
        cleaned['rel'] = 'noopener noreferrer'

    return list(cleaned.items())


class _EmbedHTMLSanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._open_stack: list[str] = []
        self._drop_depth = 0

    def _format_start_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        safe_attrs = _sanitize_attrs(tag, attrs)
        attr_str = ''.join(
            f' {name}' if val is None else f' {name}="{escape(val, quote=True)}"'
            for name, val in safe_attrs
        )
        return f'<{tag}{attr_str}>'

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self._drop_depth > 0:
            if tag in _DROP_WITH_CONTENT_TAGS:
                self._drop_depth += 1
            return

        if tag in _DROP_WITH_CONTENT_TAGS:
            self._drop_depth = 1
            return

        if tag not in _ALLOWED_TAGS:
            return

        self._parts.append(self._format_start_tag(tag, attrs))
        if tag not in _VOID_TAGS:
            self._open_stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self._drop_depth > 0 or tag in _DROP_WITH_CONTENT_TAGS or tag not in _ALLOWED_TAGS:
            return
        self._parts.append(self._format_start_tag(tag, attrs))
        if tag not in _VOID_TAGS:
            self._parts.append(f'</{tag}>')

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self._drop_depth > 0:
            if tag in _DROP_WITH_CONTENT_TAGS:
                self._drop_depth -= 1
            return

        if tag not in _ALLOWED_TAGS or tag in _VOID_TAGS:
            return

        if tag in self._open_stack:
            while self._open_stack:
                top = self._open_stack.pop()
                self._parts.append(f'</{top}>')
                if top == tag:
                    break

    def handle_data(self, data: str) -> None:
        if self._drop_depth > 0 or not data:
            return
        self._parts.append(escape(data, quote=False))

    def handle_comment(self, data: str) -> None:
        # Strip HTML comments to prevent parser-differential tricks.
        return

    def get_html(self) -> str:
        while self._open_stack:
            self._parts.append(f'</{self._open_stack.pop()}>')
        return ''.join(self._parts).strip()


def sanitize_embed_html(raw_html: str) -> str:
    """Sanitize instructor-supplied embed HTML using a strict allow-list."""
    if not raw_html:
        return ''
    parser = _EmbedHTMLSanitizer()
    parser.feed(raw_html)
    parser.close()
    return parser.get_html()
