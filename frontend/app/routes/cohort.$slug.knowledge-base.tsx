import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  useCallback,
} from "react";
import mermaid from "mermaid";
import { Link, useParams, useNavigate, useSearchParams } from "react-router";
import { useAuth } from "~/lib/auth";
import { useTheme } from "~/lib/theme";
import {
  api,
  type KnowledgeBase,
  type KnowledgeBaseArticle,
  type KnowledgeBaseSection,
} from "~/lib/api";
import {
  BookOpen,
  ChevronRight,
  ChevronDown,
  Loader2,
  Menu,
  X as XIcon,
  FileText,
  Clock,
  Search,
  ArrowLeft,
  Layers,
  LayoutDashboard,
  User,
  LogOut,
  Sun,
  Moon,
} from "lucide-react";

export function meta() {
  return [{ title: "Knowledge Base — AlgoUniversity" }];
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
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>',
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
      if (lang === "mermaid") {
        // Mermaid blocks: store raw source in a data attribute; rendered by useEffect
        out.push(
          `<pre data-mermaid data-lang="mermaid"><code>${escHtml(
            codeLines.join("\n"),
          )}</code></pre>`,
        );
      } else {
        out.push(
          `<pre data-lang="${escHtml(lang)}"><code>${escHtml(
            codeLines.join("\n"),
          )}</code></pre>`,
        );
      }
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
  ordered: boolean,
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
              ? "<ul>" +
                it.children.map((c) => `<li>${c}</li>`).join("") +
                "</ul>"
              : ""
          }</li>`,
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
              ? "<ul>" +
                it.children.map((c) => `<li>${c}</li>`).join("") +
                "</ul>"
              : ""
          }</li>`,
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
  const { user, isAuthenticated, isLoading: authLoading, logout } = useAuth();
  const { colorMode, toggleColorMode } = useTheme();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const [kb, setKb] = useState<KnowledgeBase | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [collapsedSections, setCollapsedSections] = useState<Set<number>>(
    new Set(),
  );

  const articleId = searchParams.get("article")
    ? Number(searchParams.get("article"))
    : null;

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/knowledge-base`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  async function handleLogout() {
    await logout();
    navigate("/signin");
  }

  const userInitials = user
    ? (user.name || user.email || "U")
        .split(" ")
        .map((n: string) => n[0])
        .join("")
        .slice(0, 2)
        .toUpperCase()
    : "U";

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    api
      .getKnowledgeBase(slug)
      .then((res) => setKb(res.knowledgeBase))
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Failed to load knowledge base",
        ),
      )
      .finally(() => setIsLoading(false));
  }, [isAuthenticated, slug]);

  // Flatten all articles across all sections for search + lookup
  const allArticles: KnowledgeBaseArticle[] = kb
    ? kb.sections.flatMap((s) => s.articles)
    : [];

  // Default to first article of first section
  const currentArticle: KnowledgeBaseArticle | null = kb
    ? (allArticles.find((a) => a.id === articleId) ?? allArticles[0] ?? null)
    : null;

  const selectArticle = useCallback(
    (id: number) => {
      setSearchParams({ article: String(id) }, { replace: true });
      setSidebarOpen(false);
    },
    [setSearchParams],
  );

  const toggleSection = useCallback((id: number) => {
    setCollapsedSections((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  // When searching, expand all sections automatically
  const effectiveCollapsed = search ? new Set<number>() : collapsedSections;

  const filteredSections: KnowledgeBaseSection[] = kb
    ? kb.sections
        .map((s) => ({
          ...s,
          articles: s.articles.filter((a) =>
            a.title.toLowerCase().includes(search.toLowerCase()),
          ),
        }))
        .filter((s) => s.articles.length > 0)
    : [];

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

  if (!kb || kb.sections.length === 0) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center max-w-sm">
          <FileText className="w-12 h-12 text-muted mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-foreground mb-2">
            No articles yet
          </h2>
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
      {/* ── Header ── */}
      <header className="force-dark bg-zinc-900 border-b border-zinc-800 h-14 flex items-center justify-between px-4 shrink-0 z-10">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen((p) => !p)}
            className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
            aria-label="Toggle sidebar"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="py-3">
            <Link to="/">
              <img
                src="/AlgoU_yc_white.png"
                alt="AlgoUniversity"
                className="h-8"
              />
            </Link>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleColorMode}
            aria-label="Toggle color mode"
            className="w-8 h-8 flex items-center justify-center rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
          >
            {colorMode === "dark" ? (
              <Sun className="w-4 h-4" />
            ) : (
              <Moon className="w-4 h-4" />
            )}
          </button>
          <div className="relative shrink-0" ref={dropdownRef}>
            <button
              onClick={() => setDropdownOpen((o) => !o)}
              className="w-9 h-9 rounded-full bg-primary flex items-center justify-center text-white text-sm font-bold hover:bg-primary/90 transition-colors focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-background"
              aria-label="User menu"
              aria-haspopup="true"
              aria-expanded={dropdownOpen}
            >
              {userInitials}
            </button>

            {dropdownOpen && (
              <div className="absolute right-0 top-full mt-2 w-52 rounded-xl border border-border bg-surface-1 shadow-xl shadow-black/40 overflow-hidden z-50">
                <div className="px-4 py-3 border-b border-border/50">
                  <p className="text-sm font-semibold text-foreground truncate">
                    {user?.name || "User"}
                  </p>
                  <p className="text-xs text-muted truncate mt-0.5">
                    {user?.email || ""}
                  </p>
                </div>
                <div className="py-1.5">
                  <Link
                    to="/dashboard"
                    onClick={() => setDropdownOpen(false)}
                    className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                  >
                    <LayoutDashboard className="w-4 h-4 text-muted" />
                    Dashboard
                  </Link>
                  <Link
                    to="/showcase"
                    onClick={() => setDropdownOpen(false)}
                    className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                  >
                    <Layers className="w-4 h-4 text-muted" />
                    Showcase
                  </Link>
                  <Link
                    to="/profile"
                    onClick={() => setDropdownOpen(false)}
                    className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                  >
                    <User className="w-4 h-4 text-muted" />
                    Profile
                  </Link>
                </div>
                <div className="border-t border-border/50 py-1.5">
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-primary hover:bg-primary/5 transition-colors"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign out
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* ── Secondary Nav ── */}
      <div className="force-dark bg-zinc-900/90 border-b border-zinc-800 shrink-0">
        <div className="flex items-center gap-1 px-4 h-10">
          <Link
            to={`/cohort/${slug}/hub`}
            className="hidden sm:flex items-center gap-1 text-sm text-muted hover:text-foreground transition-colors mr-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Hub
          </Link>
          <div className="hidden sm:block w-px h-4 bg-border mx-1" />
          <Link
            to={`/cohort/${slug}/curriculum`}
            className="px-3 py-1 text-sm text-muted hover:text-foreground hover:bg-surface-2 rounded-md transition-colors"
          >
            Course
          </Link>
          <button className="px-3 py-1 text-sm font-medium bg-surface-2 text-foreground rounded-md border border-border">
            Knowledge Base
          </button>
          <button
            onClick={() =>
              (window.location.href = `/cohort/${slug}/leaderboard`)
            }
            className="px-3 py-1 text-sm text-muted hover:text-foreground hover:bg-surface-2 rounded-md transition-colors"
          >
            Leaderboard
          </button>
        </div>
      </div>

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
            top-[96px] lg:top-auto bottom-0 lg:bottom-auto
            w-72 shrink-0
            bg-surface-1 border-r border-border
            flex flex-col
            transition-transform duration-200
            ${sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
          `}
        >
          {/* Search */}
          <div className="p-3 border-b border-border">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted pointer-events-none" />
              <input
                type="text"
                placeholder="Search articles..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full bg-surface-2 border border-border rounded-lg pl-8 pr-3 py-2 text-sm text-foreground placeholder:text-muted focus:outline-none focus:border-primary/50 transition-colors"
              />
            </div>
          </div>

          <nav className="flex-1 overflow-y-auto py-2">
            {filteredSections.length === 0 ? (
              <p className="text-xs text-muted px-4 py-3">No articles found.</p>
            ) : (
              filteredSections.map((section) => {
                const isCollapsed = effectiveCollapsed.has(section.id);
                return (
                  <div key={section.id}>
                    {/* Section header */}
                    <button
                      onClick={() => toggleSection(section.id)}
                      className="w-full text-left px-4 py-2.5 flex items-center gap-2 hover:bg-surface-2 transition-colors"
                    >
                      <Layers className="w-3.5 h-3.5 text-muted shrink-0" />
                      <span className="flex-1 text-xs font-semibold text-muted uppercase tracking-wide leading-snug">
                        {section.title}
                      </span>
                      {isCollapsed ? (
                        <ChevronRight className="w-3.5 h-3.5 text-muted shrink-0" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5 text-muted shrink-0" />
                      )}
                    </button>

                    {/* Articles under section */}
                    {!isCollapsed &&
                      section.articles.map((article) => {
                        const isActive = currentArticle?.id === article.id;
                        return (
                          <button
                            key={article.id}
                            onClick={() => selectArticle(article.id)}
                            className={`w-full text-left pl-8 pr-4 py-2.5 flex items-start gap-2.5 transition-colors hover:bg-surface-2 border-l-2 ${
                              isActive
                                ? "bg-primary/10 border-primary"
                                : "border-transparent"
                            }`}
                          >
                            <FileText
                              className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${isActive ? "text-primary" : "text-muted"}`}
                            />
                            <span
                              className={`text-sm leading-snug ${
                                isActive
                                  ? "text-primary font-medium"
                                  : "text-muted"
                              }`}
                            >
                              {article.title}
                            </span>
                          </button>
                        );
                      })}
                  </div>
                );
              })
            )}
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
function estimateReadTime(content: string): number {
  const words = content.trim().split(/\s+/).length;
  return Math.max(1, Math.ceil(words / 200));
}

function ArticleView({ article }: { article: KnowledgeBaseArticle }) {
  const html = renderMarkdown(article.content);
  const contentRef = useRef<HTMLDivElement>(null);
  const readTime = estimateReadTime(article.content);

  // Render Mermaid diagrams after the HTML is injected into the DOM
  useEffect(() => {
    const container = contentRef.current;
    if (!container) return;

    mermaid.initialize({ startOnLoad: false, theme: "default" });

    const mermaidBlocks =
      container.querySelectorAll<HTMLPreElement>("pre[data-mermaid]");
    mermaidBlocks.forEach(async (pre, idx) => {
      // Skip if already rendered
      if (pre.dataset.mermaidRendered) return;
      pre.dataset.mermaidRendered = "1";

      const code = pre.querySelector("code")?.textContent ?? "";
      const id = `kb-mermaid-${Date.now()}-${idx}`;

      try {
        const { svg } = await mermaid.render(id, code);
        const wrapper = document.createElement("div");
        wrapper.className = "kb-mermaid-wrapper";
        wrapper.innerHTML = svg;
        pre.replaceWith(wrapper);
      } catch {
        // Fallback: leave the pre/code block visible as plain text
        pre.removeAttribute("data-mermaid");
        pre.dataset.lang = "mermaid";
      }
    });
  }); // no deps — re-runs after every render; guard (dataset flag) prevents double-render

  useLayoutEffect(() => {
    const container = contentRef.current;
    if (!container) return;

    container.querySelectorAll("pre").forEach((pre) => {
      if (pre.querySelector(".kb-copy-btn")) return;

      const btn = document.createElement("button");
      btn.className = "kb-copy-btn";
      btn.textContent = "Copy";

      btn.addEventListener("click", async () => {
        const text =
          pre.querySelector("code")?.textContent ?? pre.textContent ?? "";
        try {
          await navigator.clipboard.writeText(text);
          btn.textContent = "Copied!";
          setTimeout(() => {
            btn.textContent = "Copy";
          }, 2000);
        } catch {
          // clipboard API unavailable
        }
      });

      pre.appendChild(btn);
    });
  }); // no deps — re-runs after every render; guard prevents duplicate buttons

  return (
    <article className="max-w-3xl mx-auto px-6 sm:px-10 py-10">
      {/* Title */}
      <h1 className="text-3xl sm:text-4xl font-bold text-foreground leading-tight mb-4">
        {article.title}
      </h1>

      {/* Meta row */}
      <div className="flex items-center gap-2 text-sm text-muted mb-6">
        <span>Updated: {formatDate(article.updatedAt)}</span>
        <span className="text-border">•</span>
        <Clock className="w-3.5 h-3.5" />
        <span>{readTime} min read</span>
      </div>

      <hr className="border-border mb-8" />

      {/* Rendered content */}
      <div
        ref={contentRef}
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
        html[data-color-mode="dark"] .kb-article-body { color: #e2e8f0; }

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
        html[data-color-mode="dark"] .kb-article-body code {
          background: rgba(255,255,255,.1);
          color: #f9a8d4;
        }
        .kb-article-body pre {
          white-space: pre;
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
        .kb-copy-btn {
          position: absolute;
          top: 10px;
          right: 14px;
          padding: 3px 10px;
          font-size: 11px;
          font-family: monospace;
          border-radius: 5px;
          border: 1px solid rgba(255,255,255,.15);
          background: rgba(255,255,255,.08);
          color: #a9b1d6;
          cursor: pointer;
          transition: background .15s, color .15s;
          line-height: 1.6;
        }
        .kb-copy-btn:hover {
          background: rgba(255,255,255,.15);
          color: #c0caf5;
        }
        /* push lang label left when both are present */
        .kb-article-body pre[data-lang]:not([data-lang=""])::before {
          right: 70px;
        }
        .kb-article-body pre > code {
          display: block;
          white-space: pre;
          color: #c0caf5 !important;
          background: transparent !important;
          padding: 0 !important;
          border: none;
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
        html[data-color-mode="dark"] .kb-article-body blockquote { color: #94a3b8; }
        .kb-article-body hr {
          border: none;
          border-top: 1px solid rgba(0,0,0,.12);
          margin: 2em 0;
        }
        html[data-color-mode="dark"] .kb-article-body hr { border-top-color: rgba(255,255,255,.1); }
        .kb-article-body strong { font-weight: 700; }
        .kb-article-body em { font-style: italic; }
        .kb-article-body a {
          color: #1a8917;
          text-decoration: underline;
          text-underline-offset: 2px;
        }
        .kb-article-body a:hover { opacity: .8; }
        /* Mermaid diagram wrapper */
        .kb-mermaid-wrapper {
          margin: 1.2em 0;
          overflow-x: auto;
          text-align: center;
        }
        .kb-mermaid-wrapper svg {
          max-width: 100%;
          height: auto;
        }
      `}</style>
    </article>
  );
}
