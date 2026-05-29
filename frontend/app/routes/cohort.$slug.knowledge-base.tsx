import { useEffect, useState, useCallback } from "react";
import { Link, useParams, useNavigate, useSearchParams } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type KnowledgeBase, type KnowledgeBaseArticle } from "~/lib/api";
import {
  ArrowLeft,
  BookOpen,
  ChevronRight,
  Loader2,
  Menu,
  X as XIcon,
  FileText,
  Clock,
} from "lucide-react";

export function meta() {
  return [{ title: "Knowledge Base | AlgoUniversity" }];
}

function escHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function inlineMd(text: string): string {
  return escHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(
      /\[([^\]]+)\]\((https?:\/\/[^\)]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
    );
}

function renderMarkdown(md: string): string {
  const lines = md.split("\n");
  const out: string[] = [];
  let i = 0;

  while (i < lines.length) {
    const raw = lines[i];
    const line = raw;

    // Fenced code block
    if (line.startsWith("```")) {
      const lang = line.slice(3).trim();
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      out.push(
        `<pre data-lang="${escHtml(lang)}"><code>${escHtml(
          codeLines.join("\n")
        )}</code></pre>`
      );
      i++;
      continue;
    }

    // Headings
    if (line.startsWith("### ")) {
      out.push(`<h3>${inlineMd(line.slice(4))}</h3>`);
      i++;
      continue;
    }
    if (line.startsWith("## ")) {
      out.push(`<h2>${inlineMd(line.slice(3))}</h2>`);
      i++;
      continue;
    }
    if (line.startsWith("# ")) {
      out.push(`<h1>${inlineMd(line.slice(2))}</h1>`);
      i++;
      continue;
    }

    // Blockquote
    if (line.startsWith("> ")) {
      const qLines: string[] = [];
      while (i < lines.length && lines[i].startsWith("> ")) {
        qLines.push(inlineMd(lines[i].slice(2)));
        i++;
      }
      out.push(`<blockquote>${qLines.join("<br/>")}</blockquote>`);
      continue;
    }

    // Horizontal rule
    if (/^[-*_]{3,}$/.test(line.trim())) {
      out.push("<hr/>");
      i++;
      continue;
    }

    // Unordered list (supports 1 level of nesting via leading spaces)
    if (/^( {0,3})[-*] /.test(line)) {
      const items = collectListItems(lines, i, false);
      out.push(buildUl(items));
      i += items.rawCount;
      continue;
    }

    // Ordered list
    if (/^\d+\. /.test(line)) {
      const items = collectListItems(lines, i, true);
      out.push(buildOl(items));
      i += items.rawCount;
      continue;
    }

    // Blank line — paragraph separator
    if (line.trim() === "") {
      i++;
      continue;
    }

    // Paragraph — collect consecutive non-special lines
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !lines[i].startsWith("#") &&
      !lines[i].startsWith(">") &&
      !lines[i].startsWith("```") &&
      !/^( {0,3})[-*] /.test(lines[i]) &&
      !/^\d+\. /.test(lines[i]) &&
      !/^[-*_]{3,}$/.test(lines[i].trim())
    ) {
      paraLines.push(inlineMd(lines[i]));
      i++;
    }
    if (paraLines.length > 0) {
      out.push(`<p>${paraLines.join(" ")}</p>`);
    }
  }

  return out.join("\n");
}

interface ListItem {
  text: string;
  children: string[];
}
interface CollectedList {
  items: ListItem[];
  rawCount: number;
}

function collectListItems(
  lines: string[],
  start: number,
  ordered: boolean
): CollectedList {
  const topRe = ordered ? /^\d+\. (.+)/ : /^(?:[-*]) (.+)/;
  const subRe = /^([ \t]+)[-*] (.+)/;
  const items: ListItem[] = [];
  let i = start;

  while (i < lines.length) {
    const m = lines[i].match(topRe);
    if (!m) break;
    const item: ListItem = { text: inlineMd(m[1]), children: [] };
    i++;
    // Collect indented sub-items
    while (i < lines.length && subRe.test(lines[i])) {
      const sm = lines[i].match(subRe)!;
      item.children.push(inlineMd(sm[2]));
      i++;
    }
    items.push(item);
  }

  return { items, rawCount: i - start };
}

function buildUl(collected: CollectedList): string {
  return (
    "<ul>" +
    collected.items
      .map(
        (it) =>
          `<li>${it.text}${
            it.children.length
              ? "<ul>" + it.children.map((c) => `<li>${c}</li>`).join("") + "</ul>"
              : ""
          }</li>`
      )
      .join("") +
    "</ul>"
  );
}

function buildOl(collected: CollectedList): string {
  return (
    "<ol>" +
    collected.items
      .map(
        (it) =>
          `<li>${it.text}${
            it.children.length
              ? "<ul>" + it.children.map((c) => `<li>${c}</li>`).join("") + "</ul>"
              : ""
          }</li>`
      )
      .join("") +
    "</ol>"
  );
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

// ---------------------------------------------------------------------------
// Page component
// ---------------------------------------------------------------------------
export default function KnowledgeBasePage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [kb, setKb] = useState<KnowledgeBase | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const articleId = searchParams.get("article")
    ? Number(searchParams.get("article"))
    : null;

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/knowledge-base`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    api
      .getKnowledgeBase(slug)
      .then((res) => setKb(res.knowledgeBase))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load knowledge base")
      )
      .finally(() => setIsLoading(false));
  }, [isAuthenticated, slug]);

  // Default to first article
  const currentArticle: KnowledgeBaseArticle | null = kb
    ? (kb.articles.find((a) => a.id === articleId) ?? kb.articles[0] ?? null)
    : null;

  const selectArticle = useCallback(
    (id: number) => {
      setSearchParams({ article: String(id) }, { replace: true });
      setSidebarOpen(false);
    },
    [setSearchParams]
  );

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center max-w-sm">
          <BookOpen className="w-12 h-12 text-muted mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-foreground mb-2">
            Knowledge Base Unavailable
          </h2>
          <p className="text-sm text-muted mb-6">{error}</p>
          <Link
            to={`/cohort/${slug}/hub`}
            className="text-sm text-primary underline underline-offset-2"
          >
            Back to Course Hub
          </Link>
        </div>
      </div>
    );
  }

  if (!kb || kb.articles.length === 0) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center max-w-sm">
          <FileText className="w-12 h-12 text-muted mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-foreground mb-2">No articles yet</h2>
          <p className="text-sm text-muted mb-6">
            The knowledge base is empty. Check back later.
          </p>
          <Link
            to={`/cohort/${slug}/hub`}
            className="text-sm text-primary underline underline-offset-2"
          >
            Back to Course Hub
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-background overflow-hidden">
      {/* ── Top bar ── */}
      <header className="shrink-0 h-14 bg-surface-1 border-b border-border flex items-center px-4 gap-3">
        {/* Mobile sidebar toggle */}
        <button
          className="lg:hidden p-1.5 rounded-md hover:bg-surface-2 transition-colors text-muted"
          onClick={() => setSidebarOpen((p) => !p)}
          aria-label="Toggle sidebar"
        >
          {sidebarOpen ? <XIcon className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>

        <Link
          to={`/cohort/${slug}/hub`}
          className="flex items-center gap-1.5 text-sm text-muted hover:text-foreground transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span className="hidden sm:inline">Course Hub</span>
        </Link>

        <span className="text-border hidden sm:inline">·</span>

        <div className="flex items-center gap-2 min-w-0">
          <BookOpen className="w-4 h-4 text-violet-500 shrink-0" />
          <span className="text-sm font-semibold text-foreground truncate">
            {kb.title}
          </span>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden relative">
        {/* ── Mobile sidebar overlay ── */}
        {sidebarOpen && (
          <div
            className="fixed inset-0 z-20 bg-black/40 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* ── Sidebar ── */}
        <aside
          className={`
            fixed lg:relative z-30 lg:z-auto
            top-14 lg:top-auto bottom-0 lg:bottom-auto
            w-72 shrink-0
            bg-surface-1 border-r border-border
            flex flex-col
            transition-transform duration-200
            ${sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
          `}
        >
          <div className="p-4 border-b border-border">
            <p className="text-[11px] font-semibold text-muted uppercase tracking-wider">
              {kb.articles.length} {kb.articles.length === 1 ? "article" : "articles"}
            </p>
          </div>

          <nav className="flex-1 overflow-y-auto py-2">
            {kb.articles.map((article, idx) => {
              const isActive = currentArticle?.id === article.id;
              return (
                <button
                  key={article.id}
                  onClick={() => selectArticle(article.id)}
                  className={`
                    w-full text-left px-4 py-3 flex items-start gap-3
                    transition-colors hover:bg-surface-2
                    ${isActive ? "bg-violet-500/10 border-l-2 border-violet-500" : "border-l-2 border-transparent"}
                  `}
                >
                  <span
                    className={`mt-0.5 text-xs font-bold shrink-0 w-5 h-5 rounded-full flex items-center justify-center
                      ${isActive ? "bg-violet-500 text-white" : "bg-surface-2 text-muted"}`}
                  >
                    {idx + 1}
                  </span>
                  <span
                    className={`text-sm leading-snug ${
                      isActive ? "font-semibold text-foreground" : "text-muted"
                    }`}
                  >
                    {article.title}
                  </span>
                  {isActive && (
                    <ChevronRight className="w-3.5 h-3.5 text-violet-500 ml-auto shrink-0 mt-0.5" />
                  )}
                </button>
              );
            })}
          </nav>
        </aside>

        {/* ── Article content ── */}
        <main className="flex-1 overflow-y-auto">
          {currentArticle ? (
            <ArticleView article={currentArticle} />
          ) : (
            <div className="flex items-center justify-center h-full text-muted text-sm">
              Select an article from the sidebar.
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Article view — Medium-style
// ---------------------------------------------------------------------------
function ArticleView({ article }: { article: KnowledgeBaseArticle }) {
  const html = renderMarkdown(article.content);

  return (
    <article className="max-w-2xl mx-auto px-6 py-12">
      {/* Meta */}
      <div className="flex items-center gap-2 text-xs text-muted mb-6">
        <Clock className="w-3.5 h-3.5" />
        <span>Updated {formatDate(article.updatedAt)}</span>
      </div>

      {/* Rendered content */}
      <div
        className="kb-article-body"
        dangerouslySetInnerHTML={{ __html: html }}
      />

      <style>{`
        .kb-article-body {
          color: #292929;
          font-size: 17px;
          line-height: 1.85;
          word-break: break-word;
        }
        /* Dark mode */
        @media (prefers-color-scheme: dark) {
          .kb-article-body { color: #e2e8f0; }
        }

        .kb-article-body h1 {
          font-size: 2.1em;
          font-weight: 800;
          letter-spacing: -.025em;
          line-height: 1.15;
          margin: 0 0 .55em;
          color: inherit;
        }
        .kb-article-body h2 {
          font-size: 1.5em;
          font-weight: 700;
          letter-spacing: -.02em;
          margin: 1.6em 0 .5em;
          color: inherit;
        }
        .kb-article-body h3 {
          font-size: 1.2em;
          font-weight: 700;
          margin: 1.4em 0 .4em;
          color: inherit;
        }
        .kb-article-body p {
          margin: .9em 0;
        }
        .kb-article-body ul {
          list-style: disc;
          padding-left: 1.6em;
          margin: .7em 0;
        }
        .kb-article-body ol {
          list-style: decimal;
          padding-left: 1.6em;
          margin: .7em 0;
        }
        .kb-article-body ul ul {
          list-style: circle;
          margin: .3em 0;
        }
        .kb-article-body li {
          margin: .35em 0;
          line-height: 1.75;
        }
        .kb-article-body code {
          background: rgba(0,0,0,.06);
          color: #c7254e;
          padding: .15em .4em;
          border-radius: 4px;
          font-family: 'Menlo', 'Courier New', monospace;
          font-size: .85em;
        }
        @media (prefers-color-scheme: dark) {
          .kb-article-body code {
            background: rgba(255,255,255,.1);
            color: #f9a8d4;
          }
        }
        .kb-article-body pre {
          background: #1a1b26;
          color: #c0caf5;
          border-radius: 10px;
          padding: 20px 24px;
          overflow-x: auto;
          margin: 1.2em 0;
          position: relative;
        }
        .kb-article-body pre[data-lang]:not([data-lang=""])::before {
          content: attr(data-lang);
          position: absolute;
          top: 10px;
          right: 14px;
          font-size: 11px;
          font-family: monospace;
          color: #565f89;
          text-transform: uppercase;
          letter-spacing: .06em;
        }
        .kb-article-body pre code {
          background: none;
          color: inherit;
          padding: 0;
          border-radius: 0;
          font-size: .88em;
          line-height: 1.6;
        }
        .kb-article-body blockquote {
          border-left: 3px solid #a0a0a0;
          padding: .5em 1.2em;
          margin: 1em 0;
          color: #666;
          font-style: italic;
        }
        @media (prefers-color-scheme: dark) {
          .kb-article-body blockquote { color: #94a3b8; }
        }
        .kb-article-body hr {
          border: none;
          border-top: 1px solid rgba(0,0,0,.12);
          margin: 2em 0;
        }
        @media (prefers-color-scheme: dark) {
          .kb-article-body hr { border-top-color: rgba(255,255,255,.1); }
        }
        .kb-article-body strong { font-weight: 700; }
        .kb-article-body em { font-style: italic; }
        .kb-article-body a {
          color: #1a8917;
          text-decoration: underline;
          text-underline-offset: 2px;
        }
        .kb-article-body a:hover { opacity: .8; }
      `}</style>
    </article>
  );
}
