"use client";

import { useState, useEffect } from "react";
import { useParams, useNavigate, useSearchParams, Link } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type CurriculumResponse, type CurriculumLesson, type CurriculumModule } from "~/lib/api";
import { LectureThread } from "~/components/LectureThread";
import {
  MessageSquare,
  ChevronDown,
  ChevronRight,
  Loader2,
  ArrowLeft,
  GraduationCap,
  BookOpen,
  Trophy,
  Menu,
  X as XIcon,
} from "lucide-react";

export function meta() {
  return [{ title: "Discussion — AlgoUniversity" }];
}

export default function DiscussionPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  const [curriculum, setCurriculum] = useState<CurriculumResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [expandedModules, setExpandedModules] = useState<Set<number>>(new Set());

  const lessonIdParam = searchParams.get("lesson");
  const [selectedLessonId, setSelectedLessonId] = useState<number | null>(
    lessonIdParam ? Number(lessonIdParam) : null
  );

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/discussion`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    if (!slug) return;
    api.getCurriculum(slug)
      .then((data) => {
        setCurriculum(data);
        // Expand all modules by default
        setExpandedModules(new Set(data.modules.map((m) => m.id)));
        // Default to first lesson if none selected
        if (!lessonIdParam && data.modules.length > 0 && data.modules[0].lessons.length > 0) {
          const firstLesson = data.modules[0].lessons[0];
          setSelectedLessonId(firstLesson.id);
          setSearchParams({ lesson: String(firstLesson.id) }, { replace: true });
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [slug]);

  const allLessons: CurriculumLesson[] = curriculum?.modules.flatMap((m) => m.lessons) ?? [];
  const selectedLesson = allLessons.find((l) => l.id === selectedLessonId) ?? null;
  const cohortName = curriculum?.cohort.name ?? "";

  function selectLesson(lesson: CurriculumLesson) {
    setSelectedLessonId(lesson.id);
    setSearchParams({ lesson: String(lesson.id) }, { replace: true });
    setSidebarOpen(false);
  }

  function toggleModule(id: number) {
    setExpandedModules((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  if (authLoading || loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <Loader2 className="w-6 h-6 animate-spin text-muted" />
      </div>
    );
  }

  if (!curriculum) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <p className="text-muted text-sm">Failed to load curriculum.</p>
      </div>
    );
  }

  const tabBase = "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors";
  const tabActive = "bg-secondary text-foreground";
  const tabInactive = "text-muted hover:text-foreground hover:bg-surface-2";

  return (
    <div className="h-screen flex flex-col bg-background overflow-hidden">

      {/* ── Top nav ── */}
      <header className="force-dark bg-zinc-900 border-b border-zinc-800 h-14 flex items-center justify-between px-4 shrink-0 z-10">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen((v) => !v)}
            className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? <XIcon className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <Link to="/">
            <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8" />
          </Link>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted">
          <span className="hidden sm:inline font-medium text-foreground truncate max-w-[180px]">{cohortName}</span>
        </div>
      </header>

      {/* ── Tab bar ── */}
      <div className="force-dark bg-zinc-900/90 border-b border-zinc-800 shrink-0">
        <div className="max-w-full px-4 h-12 flex items-center gap-2">
          <Link
            to={`/cohort/${slug}/hub`}
            className={`hidden sm:flex items-center gap-1.5 text-sm text-muted hover:text-foreground transition-colors mr-2`}
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Hub
          </Link>
          <span className="hidden sm:block text-zinc-700 mx-1">|</span>
          <nav className="flex items-center gap-1">
            <Link to={`/cohort/${slug}/curriculum`} className={`${tabBase} ${tabInactive}`}>
              <GraduationCap className="w-4 h-4 shrink-0" />
              <span className="hidden sm:inline">Course</span>
            </Link>
            <Link to={`/cohort/${slug}/knowledge-base`} className={`${tabBase} ${tabInactive}`}>
              <BookOpen className="w-4 h-4 shrink-0" />
              <span className="hidden sm:inline">Knowledge Base</span>
            </Link>
            <span className={`${tabBase} ${tabActive}`}>
              <MessageSquare className="w-4 h-4 shrink-0" />
              <span className="hidden sm:inline">Discussion</span>
            </span>
            <Link to={`/cohort/${slug}/leaderboard`} className={`${tabBase} ${tabInactive}`}>
              <Trophy className="w-4 h-4 shrink-0" />
              <span className="hidden sm:inline">Leaderboard</span>
            </Link>
          </nav>
        </div>
      </div>

      {/* ── Body ── */}
      <div className="flex flex-1 overflow-hidden relative">

        {/* Mobile sidebar overlay */}
        {sidebarOpen && (
          <div
            className="fixed inset-0 z-20 bg-black/50 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* ── Sidebar ── */}
        <aside className={`
          w-72 shrink-0 border-r border-border bg-surface-1 flex flex-col overflow-hidden
          lg:relative lg:translate-x-0 lg:z-auto
          fixed inset-y-0 left-0 z-30 transition-transform duration-200
          ${sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
        `}
          style={{ top: "6.5rem" }}
        >
          <div className="px-4 py-3 border-b border-border shrink-0">
            <p className="text-xs font-semibold text-muted uppercase tracking-wider">Course Lessons</p>
          </div>

          <div className="flex-1 overflow-y-auto">
            {curriculum.modules.map((mod: CurriculumModule) => {
              const isExpanded = expandedModules.has(mod.id);
              return (
                <div key={mod.id}>
                  {/* Module header */}
                  <button
                    onClick={() => toggleModule(mod.id)}
                    className="w-full flex items-center gap-2 px-4 py-3 hover:bg-surface-2 transition-colors text-left"
                  >
                    {isExpanded
                      ? <ChevronDown className="w-3.5 h-3.5 text-muted shrink-0" />
                      : <ChevronRight className="w-3.5 h-3.5 text-muted shrink-0" />
                    }
                    <span className="text-xs font-semibold text-muted uppercase tracking-wide leading-snug flex-1">
                      {mod.title}
                    </span>
                    <span className="text-xs text-muted">{mod.lessons.length}</span>
                  </button>

                  {/* Lessons */}
                  {isExpanded && mod.lessons.map((lesson: CurriculumLesson) => {
                    const isActive = lesson.id === selectedLessonId;
                    return (
                      <button
                        key={lesson.id}
                        onClick={() => selectLesson(lesson)}
                        className={`w-full text-left pl-8 pr-4 py-2.5 flex items-start gap-2.5 transition-colors border-l-2 ${
                          isActive
                            ? "border-primary bg-primary/5 text-foreground"
                            : "border-transparent hover:bg-surface-2 text-muted hover:text-foreground"
                        }`}
                      >
                        <MessageSquare className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${isActive ? "text-primary" : "text-muted"}`} />
                        <span className="text-sm leading-snug">{lesson.title}</span>
                      </button>
                    );
                  })}
                </div>
              );
            })}
          </div>
        </aside>

        {/* ── Main content ── */}
        <main className="flex-1 overflow-y-auto">
          {selectedLesson ? (
            <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
              {/* Lesson title */}
              <div className="mb-6">
                <p className="text-xs text-muted uppercase tracking-wider font-medium mb-1">
                  {curriculum.modules.find((m) =>
                    m.lessons.some((l) => l.id === selectedLesson.id)
                  )?.title}
                </p>
                <h1 className="text-xl font-bold text-foreground">{selectedLesson.title}</h1>
                <Link
                  to={`/cohort/${slug}/curriculum?lesson=${selectedLesson.id}`}
                  className="inline-flex items-center gap-1 text-xs text-muted hover:text-primary transition-colors mt-1.5"
                >
                  <GraduationCap className="w-3.5 h-3.5" />
                  Go to lesson
                </Link>
              </div>

              <LectureThread
                lessonId={selectedLesson.id}
                cohortSlug={slug!}
                fullPage
              />
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-center px-4">
              <div>
                <MessageSquare className="w-12 h-12 text-muted mx-auto mb-3 opacity-30" />
                <p className="text-sm text-muted">Select a lesson to view its discussion</p>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
