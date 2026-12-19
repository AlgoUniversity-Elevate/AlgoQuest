// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect, useRef } from "react";
import { Search, PlayCircle, BookOpen, FileQuestion, X, FileText, Loader2 } from "lucide-react";
import { useNavigate } from "react-router";
import { formatTranscriptTime } from "~/components/curriculum/VideoTranscript";
import { fetchSearchIndex, type SearchItem } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";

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
  const [transcriptMatches, setTranscriptMatches] = useState<{ query: string; items: SearchItem[] } | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [hasFetched, setHasFetched] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const modalRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setIsOpen((prev) => !prev);
      }
      if (e.key === "Escape") {
        setIsOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    setIsLoading(true);
    setHasFetched(false);
    setTranscriptMatches(null);
    fetchSearchIndex(cohortSlug)
      .then((res) => {
        if (!cancelled) {
          setItems(res.items || []);
          setHasFetched(true);
        }
      })
      .catch(() => { if (!cancelled) setItems([]); })
      .finally(() => { if (!cancelled) setIsLoading(false); });
    return () => { cancelled = true; };
  }, [isOpen, cohortSlug]);

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 100);
    } else {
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

  useEffect(() => {
    const q = query.trim();
    if (!isOpen || q.length < 2) return;
    let cancelled = false;
    const timer = window.setTimeout(() => {
      fetchSearchIndex(cohortSlug, q).then((response) => {
        if (!cancelled) setTranscriptMatches({ query: q, items: response.items.filter((item) => item.timestamp !== undefined) });
      }).catch(() => {});
    }, 250);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [query, isOpen, cohortSlug]);

  const normalizedQuery = query.trim().toLowerCase();
  const filteredItems = [
    ...items.filter(item => item.title.toLowerCase().includes(normalizedQuery) ||
      item.moduleTitle.toLowerCase().includes(normalizedQuery)),
    ...(transcriptMatches?.query === query.trim() ? transcriptMatches.items : []),
  ];
  useEffect(() => {
    const q = query.trim();
    if (!isOpen || q.length < 2 || !hasFetched) return;
    const t = setTimeout(() => {
      track(AnalyticsEvent.SEARCH_PERFORMED, { query: q.slice(0, 100), result_count: filteredItems.length, cohort_slug: cohortSlug });
    }, 800);
    return () => clearTimeout(t);
  }, [query, isOpen, hasFetched]);

  const getIcon = (type: string) => {
    if (type === "video") return <PlayCircle className="w-4 h-4 text-primary" />;
    if (type === "notes") return <FileText className="w-4 h-4 text-primary" />;
    if (type === "mcq" || type === "assignment") return <FileQuestion className="w-4 h-4 text-primary" />;
    return <BookOpen className="w-4 h-4 text-primary" />;
  };

  const handleSelect = (item: SearchItem) => {
    track(AnalyticsEvent.SEARCH_RESULT_CLICKED, { lesson_id: item.lessonId, result_type: item.type, query_length: query.trim().length });
    setIsOpen(false);
    const targetSlug = item.cohortSlug || cohortSlug;
    if (targetSlug) {
      const timestamp = item.timestamp !== undefined ? `&t=${item.timestamp}` : "";
      navigate(`/cohort/${targetSlug}/curriculum?lessonId=${item.lessonId}${timestamp}`);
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
      >
        <Search className="w-4 h-4" />
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-start justify-center pt-[10vh] px-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
          <div 
            ref={modalRef}
            className="relative bg-surface-1 border border-border w-full max-w-2xl rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[80vh]"
          >
            <div className="flex items-center px-4 py-3 border-b border-border gap-3">
              <Search className="w-5 h-5 text-muted shrink-0" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search lessons, notes, videos..."
                className="flex-1 bg-transparent border-none outline-none text-foreground text-lg placeholder:text-muted"
              />
              <button 
                onClick={() => setIsOpen(false)}
                className="p-1 rounded-md text-muted hover:bg-surface-2 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <div className="overflow-y-auto flex-1 p-2">
              {isLoading ? (
                <div className="py-12 flex items-center justify-center">
                  <Loader2 className="w-6 h-6 text-primary animate-spin" />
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
                  {filteredItems.map(item => (
                    <button
                      key={item.id}
                      onClick={() => handleSelect(item)}
                      className="flex items-center gap-4 p-3 rounded-lg hover:bg-surface-2 transition-colors text-left w-full group"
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
                          {item.timestamp !== undefined && ` · ${formatTranscriptTime(item.timestamp)}`}
                        </div>
                        {item.excerpt && <div className="text-xs text-muted truncate">{item.excerpt}</div>}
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
