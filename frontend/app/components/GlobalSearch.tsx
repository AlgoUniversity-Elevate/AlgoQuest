// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect, useRef } from "react";
import { Search, PlayCircle, BookOpen, FileQuestion, X, FileText, Loader2 } from "lucide-react";
import { useNavigate } from "react-router";
import { fetchSearchIndex, type SearchItem } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { useDialogFocus } from "~/hooks/useDialogFocus";

export function GlobalSearch({
  cohortSlug,
  className,
}: {
  cohortSlug?: string;
  className?: string;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<SearchItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasFetched, setHasFetched] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const modalRef = useRef<HTMLDivElement>(null);
  const resultsRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  const closeSearch = () => setIsOpen(false);

  useDialogFocus({
    isOpen,
    containerRef: modalRef,
    initialFocusRef: inputRef,
    onClose: closeSearch,
  });

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setIsOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (isOpen && !hasFetched && !isLoading) {
      setIsLoading(true);
      fetchSearchIndex(cohortSlug)
        .then((res) => {
          setItems(res.items || []);
          setHasFetched(true);
        })
        .catch(console.error)
        .finally(() => setIsLoading(false));
    }
  }, [isOpen, cohortSlug, hasFetched, isLoading]);

  useEffect(() => {
    if (!isOpen) {
      setQuery("");
    }
  }, [isOpen]);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (isOpen && modalRef.current && !modalRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };

    if (isOpen) {
      document.addEventListener("mousedown", handleOutsideClick);
    }
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [isOpen]);

  const filteredItems = items.filter((item) =>
    item.title.toLowerCase().includes(query.toLowerCase()) ||
    item.moduleTitle.toLowerCase().includes(query.toLowerCase())
  );

  useEffect(() => {
    const q = query.trim();
    if (!isOpen || q.length < 2 || !hasFetched) return;
    const t = setTimeout(() => {
      track(AnalyticsEvent.SEARCH_PERFORMED, { query: q.slice(0, 100), result_count: filteredItems.length, cohort_slug: cohortSlug });
    }, 800);
    return () => clearTimeout(t);
  }, [query, isOpen, hasFetched]);

  const getIcon = (type: string) => {
    if (type === "video") return <PlayCircle className="w-4 h-4 text-primary" aria-hidden="true" />;
    if (type === "notes") return <FileText className="w-4 h-4 text-primary" aria-hidden="true" />;
    if (type === "mcq" || type === "assignment") return <FileQuestion className="w-4 h-4 text-primary" aria-hidden="true" />;
    return <BookOpen className="w-4 h-4 text-primary" aria-hidden="true" />;
  };

  const handleSelect = (item: SearchItem) => {
    track(AnalyticsEvent.SEARCH_RESULT_CLICKED, { lesson_id: item.lessonId, result_type: item.type, query_length: query.trim().length });
    setIsOpen(false);
    const targetSlug = item.cohortSlug || cohortSlug;
    if (targetSlug) {
      navigate(`/cohort/${targetSlug}/curriculum?lessonId=${item.lessonId}`);
    }
  };

  const handleInputOrResultKeyDown = (e: React.KeyboardEvent<HTMLElement>) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    const buttons = Array.from(
      resultsRef.current?.querySelectorAll<HTMLButtonElement>("button") ?? []
    );
    if (buttons.length === 0) return;

    e.preventDefault();
    const activeIndex = buttons.indexOf(document.activeElement as HTMLButtonElement);
    if (e.key === "ArrowDown") {
      const next = activeIndex < 0 ? 0 : (activeIndex + 1) % buttons.length;
      buttons[next]?.focus();
    } else if (activeIndex <= 0) {
      inputRef.current?.focus();
    } else {
      buttons[activeIndex - 1]?.focus();
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className={className || "p-2 text-muted hover:text-foreground hover:bg-surface-2 rounded-xl transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"}
        title="Search (Cmd+K)"
        aria-label="Search (Cmd+K)"
        aria-haspopup="dialog"
        aria-expanded={isOpen}
      >
        <Search className="w-4 h-4" aria-hidden="true" />
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-start justify-center pt-[10vh] px-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" aria-hidden="true" />
          <div
            ref={modalRef}
            role="dialog"
            aria-modal="true"
            aria-label="Search course content"
            tabIndex={-1}
            className="relative bg-surface-1 border border-border w-full max-w-2xl rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[80vh] focus:outline-none"
          >
            <div className="flex items-center px-4 py-3 border-b border-border gap-3">
              <Search className="w-5 h-5 text-muted shrink-0" aria-hidden="true" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleInputOrResultKeyDown}
                placeholder="Search lessons, notes, videos..."
                aria-label="Search lessons, notes, videos"
                className="flex-1 bg-transparent border-none outline-none text-foreground text-lg placeholder:text-muted"
              />
              <button
                type="button"
                onClick={closeSearch}
                aria-label="Close search"
                className="p-1 rounded-md text-muted hover:text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <X className="w-5 h-5" aria-hidden="true" />
              </button>
            </div>

            <div ref={resultsRef} className="overflow-y-auto flex-1 p-2" role="region" aria-label="Search results" aria-live="polite">
              {isLoading ? (
                <div className="py-12 flex items-center justify-center">
                  <Loader2 className="w-6 h-6 text-primary animate-spin motion-reduce:animate-none" aria-label="Loading search results" />
                </div>
              ) : query === "" ? (
                <div className="py-12 text-center text-muted">
                  Type to start searching...
                </div>
              ) : filteredItems.length === 0 ? (
                <div className="py-12 text-center text-muted">
                  No results found for "{query}"
                </div>
              ) : (
                <div className="flex flex-col gap-1">
                  {filteredItems.map((item) => (
                    <button
                      type="button"
                      key={item.id}
                      onClick={() => handleSelect(item)}
                      onKeyDown={handleInputOrResultKeyDown}
                      className="flex items-center gap-4 p-3 rounded-lg hover:bg-surface-2 transition-colors text-left w-full group focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:bg-surface-2"
                    >
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0 group-hover:bg-primary/20 transition-colors">
                        {getIcon(item.type)}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-foreground truncate">
                          {item.title}
                        </div>
                        <div className="text-xs text-muted truncate">
                          {item.moduleTitle} • <span className="capitalize">{item.type}</span>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
