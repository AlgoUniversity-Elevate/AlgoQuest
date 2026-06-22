import { useState, useEffect, useCallback, useRef, forwardRef, useImperativeHandle } from "react";
import { useParams, useNavigate, useSearchParams, Link } from "react-router";
import { useAuth } from "~/lib/auth";
import {
  api,
  type CurriculumModule,
  type CurriculumLesson,
  type CurriculumMCQ,
  type CurriculumResponse,
  type CurriculumEmbed,
  type VideoNote,
  type LessonPost,
} from "~/lib/api";
import { useScreenProtection } from "~/hooks/useScreenProtection";
import { WatermarkOverlay } from "~/components/curriculum/WatermarkOverlay";

import {
  Play,
  FileText,
  HelpCircle,
  Layers,
  ChevronDown,
  ChevronRight,
  ChevronLeft,
  Download,
  CheckCircle,
  XCircle,
  Circle,
  Loader2,
  BookOpen,
  ArrowLeft,
  Eye,
  EyeOff,
  ExternalLink,
  Menu,
  X as XIcon,
  PenLine,
  Trash2,
  StickyNote,
  MessageSquare,
  ThumbsUp,
  Send,
  ChevronUp,
  Pin,
  Maximize,
  Minimize,
  RefreshCw,
  LayoutDashboard,
  User,
  LogOut,
  ArrowRight,
} from "lucide-react";

export function meta() {
  return [{ title: "Course — AlgoUniversity" }];
}

function LessonIcon({
  type,
  className = "w-4 h-4",
}: {
  type: string;
  className?: string;
}) {
  switch (type) {
    case "video":
      return <Play className={className} />;
    case "notes":
      return <FileText className={className} />;
    case "mcq":
      return <HelpCircle className={className} />;
    default:
      return <Layers className={className} />;
  }
}

function Sidebar({
  modules,
  currentLessonId,
  onSelectLesson,
  onCompleteLesson,
}: {
  modules: CurriculumModule[];
  currentLessonId: number | null;
  onSelectLesson: (lessonId: number) => void;
  onCompleteLesson: (lessonId: number, completed: boolean) => void;
}) {
  const [collapsed, setCollapsed] = useState<Record<number, boolean>>({});

  const toggle = (moduleId: number) =>
    setCollapsed((prev) => ({ ...prev, [moduleId]: !prev[moduleId] }));

  return (
    <nav className="h-full overflow-y-auto bg-surface-1 flex flex-col">
      <div className="px-4 py-3 border-b border-border">
        <p className="text-xs font-bold text-foreground uppercase tracking-widest">
          Course Content
        </p>
      </div>
      <div className="flex-1 overflow-y-auto">
        {modules.map((mod, modIndex) => {
          const isOpen = !collapsed[mod.id];
          return (
            <div key={mod.id} className="border-b border-border">
              <button
                onClick={() => toggle(mod.id)}
                className="w-full flex items-start justify-between px-4 py-3 text-left hover:bg-surface-2 transition-colors"
              >
                <span className="flex-1 min-w-0">
                  <span className="block text-[10px] font-semibold text-muted uppercase tracking-wider mb-0.5">
                    Section {modIndex + 1}
                  </span>
                  <span className="text-sm font-semibold text-foreground line-clamp-2">
                    {mod.title}
                  </span>
                  {mod.batches.length > 0 && (
                    <span className="flex flex-wrap gap-1 mt-1">
                      {mod.batches.map((b) => (
                        <span
                          key={b.id}
                          className="text-[10px] font-semibold text-primary/80 uppercase tracking-wide bg-primary/10 px-1.5 py-0.5 rounded"
                        >
                          {b.name}
                        </span>
                      ))}
                    </span>
                  )}
                </span>
                {isOpen ? (
                  <ChevronDown className="w-4 h-4 text-muted shrink-0 ml-2 mt-0.5" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-muted shrink-0 ml-2 mt-0.5" />
                )}
              </button>
              {isOpen && (
                <ul>
                  {mod.lessons.map((lesson) => {
                    const isActive = lesson.id === currentLessonId;
                    const isLocked =
                      !lesson.isFreePreview &&
                      !(
                        "video" in lesson ||
                        "notes" in lesson ||
                        "mcqs" in lesson
                      );
                    return (
                      <li
                        key={lesson.id}
                        className={[
                          "relative flex items-start gap-3 px-4 py-2.5 cursor-pointer transition-colors",
                          isActive
                            ? "bg-primary/10 border-l-2 border-primary"
                            : "border-l-2 border-transparent hover:bg-surface-2",
                        ].join(" ")}
                        onClick={() => !isLocked && onSelectLesson(lesson.id)}
                      >
                        {/* Completion toggle on left */}
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onCompleteLesson(lesson.id, !lesson.completed);
                          }}
                          className="shrink-0 mt-0.5"
                        >
                          {lesson.completed ? (
                            <CheckCircle className="w-4 h-4 text-green-500" />
                          ) : (
                            <Circle className={`w-4 h-4 ${isActive ? "text-primary" : "text-muted"} hover:text-green-500 transition-colors`} />
                          )}
                        </button>

                        {/* Title + meta */}
                        <div className="flex-1 min-w-0">
                          <p className={`text-sm leading-snug ${isActive ? "text-primary font-medium" : "text-foreground"}`}>
                            {lesson.title}
                          </p>
                          <p className="flex items-center gap-1 text-xs text-muted mt-0.5">
                            <LessonIcon type={lesson.lessonType} className="w-3 h-3" />
                            <span className="capitalize">{lesson.lessonType}</span>
                          </p>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </nav>
  );
}


// ─── User initials helper ─────────────────────────────────────────────────────
function getInitials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

// ─── Top Navigation Bar ───────────────────────────────────────────────────────
function TopNav({
  slug,
  onMobileSidebarToggle,
}: {
  slug: string;
  onMobileSidebarToggle: () => void;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const handleLogout = async () => {
    setDropdownOpen(false);
    await logout();
    navigate("/");
  };

  const userInitials = user ? getInitials(user.name || user.email) : "?";

  const tabBase = "text-sm font-medium transition-colors duration-150 hover:text-foreground";
  const tabInactive = "text-muted";
  const tabActive = "text-foreground bg-secondary rounded-md px-3 py-1.5";

  return (
    <header className="sticky top-0 z-30 border-b border-border/50 bg-background/95 backdrop-blur-md">
      {/* ── Top bar ── */}
      <div className="bg-surface-1 border-b border-border h-14 flex items-center justify-between px-4 shrink-0 z-10">
        <div className="flex items-center gap-3">
          <button
            onClick={onMobileSidebarToggle}
            className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
            aria-label="Toggle sidebar"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="py-3">
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8" />
            </Link>
          </div>
        </div>

        {/* Right: user avatar + dropdown */}
        <div className="relative shrink-0" ref={dropdownRef}>
          <button
            id="curriculum-user-menu-btn"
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

      {/* ── Secondary nav tabs ── */}
      <div className="w-full px-4 h-12 flex items-center gap-4">
        <nav className="flex items-center gap-1 flex-1">
          <Link
            to={`/cohort/${slug}/hub`}
            className={`hidden sm:flex items-center gap-1.5 ${tabBase} ${tabInactive} mr-2`}
          >
            <ChevronLeft className="w-3.5 h-3.5" />
            Back to Hub
          </Link>

          <span className="hidden sm:block text-border mx-1">|</span>

          {/* Active: Course */}
          <span className={`${tabBase} ${tabActive}`}>
            Course
          </span>

          <Link
            to={`/cohort/${slug}/knowledge-base`}
            className={`${tabBase} ${tabInactive} px-3 py-1.5`}
          >
            Knowledge Base
          </Link>

          <Link
            to={`/cohort/${slug}/discussion`}
            className={`${tabBase} ${tabInactive} px-3 py-1.5`}
          >
            Discussion
          </Link>
          <Link
            to={`/cohort/${slug}/leaderboard`}
            className={`${tabBase} ${tabInactive} px-3 py-1.5`}
          >
            Leaderboard
          </Link>
        </nav>
      </div>
    </header>
  );
}

function extractYouTubeId(url: string): string | null {
  const patterns = [
    /[?&]v=([^&#]+)/,
    /youtu\.be\/([^?&#]+)/,
    /youtube\.com\/embed\/([^?&#]+)/,
  ];
  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) return match[1];
  }
  return null;
}

function formatTimestamp(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) return `${h}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

// Singleton promise so the YT API script is only injected once
let ytApiPromise: Promise<void> | null = null;
function loadYouTubeAPI(): Promise<void> {
  if (ytApiPromise) return ytApiPromise;
  ytApiPromise = new Promise((resolve) => {
    if ((window as any).YT?.Player) { resolve(); return; }
    const script = document.createElement("script");
    script.src = "https://www.youtube.com/iframe_api";
    document.head.appendChild(script);
    (window as any).onYouTubeIframeAPIReady = resolve;
  });
  return ytApiPromise;
}

export interface VideoPlayerRef {
  getCurrentTime: () => number;
  seekTo: (seconds: number) => void;
}

const VideoPlayer = forwardRef<VideoPlayerRef, {
  videoUrl: string;
  thumbnailUrl?: string;
}>(function VideoPlayer({ videoUrl, thumbnailUrl }, ref) {
  const { user } = useAuth();
  const youtubeVideoId = extractYouTubeId(videoUrl);
  const ytContainerRef  = useRef<HTMLDivElement>(null);
  const ytPlayerRef     = useRef<any>(null);
  const nativeVideoRef  = useRef<HTMLVideoElement>(null);
  // Ref for the outermost wrapper — used by our custom fullscreen button
  const videoWrapperRef = useRef<HTMLDivElement>(null);

  // Whether the YouTube video has ended (used to block end-screen suggestions)
  const [ytEnded, setYtEnded] = useState(false);
  // Whether we are currently in fullscreen
  const [isFullscreen, setIsFullscreen] = useState(false);

  useImperativeHandle(ref, () => ({
    getCurrentTime: () => {
      if (youtubeVideoId) return ytPlayerRef.current?.getCurrentTime?.() ?? 0;
      return nativeVideoRef.current?.currentTime ?? 0;
    },
    seekTo: (seconds: number) => {
      if (youtubeVideoId) ytPlayerRef.current?.seekTo?.(seconds, true);
      else if (nativeVideoRef.current) nativeVideoRef.current.currentTime = seconds;
    },
  }));

  // Track browser fullscreen state
  useEffect(() => {
    const onChange = () => setIsFullscreen(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange",       onChange);
    document.addEventListener("webkitfullscreenchange", onChange);
    return () => {
      document.removeEventListener("fullscreenchange",       onChange);
      document.removeEventListener("webkitfullscreenchange", onChange);
    };
  }, []);

  useEffect(() => {
    if (!youtubeVideoId || !ytContainerRef.current) return;
    let destroyed = false;
    loadYouTubeAPI().then(() => {
      if (destroyed || !ytContainerRef.current) return;
      ytPlayerRef.current = new (window as any).YT.Player(ytContainerRef.current, {
        videoId: youtubeVideoId,
        width: "100%",
        height: "100%",
        playerVars: {
          rel:           0, // limit related videos to same channel
          modestbranding: 1, // reduced YouTube branding
          iv_load_policy: 3, // hide annotations
          fs:            0, // disable YouTube's own fullscreen button
                            // → we provide our own button that fullscreens
                            //   the OUTER container so the canvas watermark
                            //   stays visible in fullscreen
        },
        events: {
          onStateChange: (event: any) => {
            // YT.PlayerState.ENDED === 0
            if (event.data === 0) setYtEnded(true);
            else                  setYtEnded(false);
          },
        },
      });
    });
    return () => {
      destroyed = true;
      ytPlayerRef.current?.destroy?.();
      ytPlayerRef.current = null;
    };
  }, [youtubeVideoId]);

  const blockContextMenu = (e: React.MouseEvent) => e.preventDefault();

  /** Toggle fullscreen on our outer container (not on the YouTube iframe). */
  const handleFullscreen = () => {
    const wrapper = videoWrapperRef.current;
    if (!wrapper) return;
    if (document.fullscreenElement) {
      document.exitFullscreen().catch(() => {});
    } else {
      wrapper.requestFullscreen().catch(() => {});
    }
  };

  /** Replay button used in the end-screen blocker overlay. */
  const handleReplay = () => {
    ytPlayerRef.current?.seekTo?.(0, true);
    ytPlayerRef.current?.playVideo?.();
    setYtEnded(false);
  };

  if (youtubeVideoId) {
    return (
      <div
        ref={videoWrapperRef}
        className="relative aspect-video w-full rounded-lg overflow-hidden bg-black"
        onContextMenu={blockContextMenu}
      >
        {/* YouTube iframe injected here by the IFrame API */}
        <div ref={ytContainerRef} className="w-full h-full" />

        {/*
          End-screen suggestion blocker.
          When the video ends, YouTube shows "More videos" cards and a
          "Watch on YouTube" prompt over the iframe. Because the iframe is
          cross-origin we cannot CSS-target those elements, so we place an
          opaque overlay over the centre of the player (leaving the thin
          controls bar at the bottom untouched via pointer-events on children).
        */}
        {ytEnded && (
          <div
            className="absolute inset-0 bg-black/90 flex flex-col items-center justify-center gap-4 z-30"
            onClick={(e) => e.stopPropagation()}
          >
            <p className="text-white/70 text-sm">Video complete</p>
            <button
              onClick={handleReplay}
              className="flex items-center gap-2 bg-white text-black font-semibold text-sm px-5 py-2.5 rounded-full hover:bg-white/90 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              Watch again
            </button>
          </div>
        )}

        {/* Canvas watermark — CSS-proof, re-inserted by MutationObserver */}
        <WatermarkOverlay
          userName={user?.name ?? ""}
          userEmail={user?.email ?? ""}
          userPhone={user?.phone}
        />

        {/* Custom fullscreen button (replaces YouTube's disabled fs button) */}
        <button
          onClick={handleFullscreen}
          title={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
          aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
          className="absolute bottom-2.5 right-2.5 z-40 p-1.5 rounded bg-black/60 text-white hover:bg-black/85 transition-colors"
        >
          {isFullscreen
            ? <Minimize className="w-4 h-4" />
            : <Maximize className="w-4 h-4" />}
        </button>
      </div>
    );
  }

  // ── Native <video> branch ──────────────────────────────────────────────────
  return (
    <div
      ref={videoWrapperRef}
      className="relative aspect-video w-full bg-black rounded-lg overflow-hidden"
      onContextMenu={blockContextMenu}
    >
      <video
        ref={nativeVideoRef}
        src={videoUrl}
        poster={thumbnailUrl || undefined}
        controls
        controlsList="nodownload"
        disablePictureInPicture
        className="w-full h-full"
        onContextMenu={blockContextMenu}
      />
      {/* Canvas watermark — survives CSS hiding & DOM removal */}
      <WatermarkOverlay
        userName={user?.name ?? ""}
        userEmail={user?.email ?? ""}
        userPhone={user?.phone}
      />
    </div>
  );
});

function getGoogleDocsViewerUrl(fileUrl: string): string {
  return `https://docs.google.com/viewer?url=${encodeURIComponent(fileUrl)}&embedded=true`;
}

function NotesViewer({
  notes,
}: {
  notes: NonNullable<CurriculumLesson["notes"]>;
}) {
  const [previewId, setPreviewId] = useState<number | null>(null);

  if (notes.length === 0) {
    return (
      <p className="text-muted text-sm">No notes attached to this lesson.</p>
    );
  }

  return (
    <ul className="space-y-3">
      {notes.map((note) => {
        const isOpen = previewId === note.id;
        const hasFile = !!note.fileUrl && note.fileUrl.length > 1;
        const canPreview = hasFile && note.fileType !== "other";
        return (
          <li
            key={note.id}
            className="rounded-lg border border-border bg-surface-1 overflow-hidden"
          >
            {/* Row */}
            <div className="flex items-start justify-between gap-3 p-4">
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="w-5 h-5 text-primary shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">
                    {note.title}
                  </p>
                  <p className="text-xs text-muted uppercase">
                    {note.fileType} · {note.fileSizeDisplay}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                {canPreview && (
                  <button
                    onClick={() => setPreviewId(isOpen ? null : note.id)}
                    className="flex items-center gap-1.5 text-xs text-muted hover:text-foreground transition-colors"
                  >
                    {isOpen ? (
                      <>
                        <EyeOff className="w-3.5 h-3.5" /> Close
                      </>
                    ) : (
                      <>
                        <Eye className="w-3.5 h-3.5" /> Preview
                      </>
                    )}
                  </button>
                )}
                {hasFile && note.allowDownload ? (
                  <a
                    href={note.fileUrl}
                    download
                    className="flex items-center gap-1.5 text-xs text-primary hover:underline"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download
                  </a>
                ) : hasFile && !note.allowDownload ? null : (
                  <span className="text-xs text-muted italic">No file</span>
                )}
              </div>
            </div>

            {}
            {isOpen && (
              <div className="border-t border-border bg-background">
                {note.fileType === "pdf" ? (
                  <object
                    data={note.fileUrl}
                    type="application/pdf"
                    className="w-full h-[400px] sm:h-[680px]"
                    title={note.title}
                  >
                    <div className="flex flex-col items-center justify-center h-[680px] gap-3 text-sm text-muted">
                      <p>Your browser could not render the PDF inline.</p>
                      <a
                        href={note.fileUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1.5 text-primary hover:underline"
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                        Open PDF in new tab
                      </a>
                    </div>
                  </object>
                ) : (
                  <iframe
                    src={getGoogleDocsViewerUrl(note.fileUrl)}
                    className="w-full h-[400px] sm:h-[680px]"
                    title={note.title}
                  />
                )}
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function EmbedViewer({ embeds }: { embeds: CurriculumEmbed[] }) {
  if (embeds.length === 0) return null;
  return (
    <div className="space-y-6">
      {embeds.map((embed) => (
        <div key={embed.id}>
          {embed.title && (
            <p className="text-sm font-medium text-foreground mb-2">
              {embed.title}
            </p>
          )}
          <div
            className="w-full [&_iframe]:w-full [&_iframe]:border-0 [&_iframe]:rounded-lg"
            dangerouslySetInnerHTML={{ __html: embed.embedHtml }}
          />
        </div>
      ))}
    </div>
  );
}

function MCQQuiz({
  mcqs,
  lessonId,
  cohortSlug,
  previousAttempt,
}: {
  mcqs: CurriculumMCQ[];
  lessonId: number;
  cohortSlug: string;
  previousAttempt?: { score: number; total: number } | null;
}) {
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [sessionScore, setSessionScore] = useState<number | null>(null);

  useEffect(() => {
    if (previousAttempt != null) {
      setSubmitted(true);
    }
  }, [previousAttempt]);

  const handleSelect = (mcqId: number, optionIndex: number) => {
    if (submitted) return;
    setAnswers((prev) => ({ ...prev, [mcqId]: optionIndex }));
  };

  const handleSubmit = async () => {
    const computed = mcqs.filter((q) => answers[q.id] === q.correctAnswer).length;
    setSessionScore(computed);
    setSubmitted(true);
    setSubmitting(true);
    try {
      await api.submitLessonMCQScore(cohortSlug, lessonId, computed, mcqs.length);
    } catch {
      // Non-blocking — UI already shows result
    } finally {
      setSubmitting(false);
    }
  };

  const allAnswered = mcqs.every((q) => answers[q.id] !== undefined);
  // Use sessionScore when submitted this session, fall back to previousAttempt score
  const score = sessionScore !== null ? sessionScore : (previousAttempt?.score ?? 0);
  const total = sessionScore !== null ? mcqs.length : (previousAttempt?.total ?? mcqs.length);
  const allCorrect = submitted && score === total;

  if (mcqs.length === 0) {
    return <p className="text-muted text-sm">No questions in this lesson.</p>;
  }

  return (
    <div className="space-y-8">
      {/* Previous attempt banner — shown when backend GET endpoint is live */}
      {previousAttempt && !submitted && (
        <div className="flex items-center justify-between gap-3 px-4 py-3 rounded-lg bg-surface-2 border border-border text-sm">
          <span className="text-muted">
            Previous attempt: <span className="font-semibold text-foreground">{previousAttempt.score}/{previousAttempt.total}</span>
          </span>
          <span className="text-xs text-muted">Retake below to improve your score</span>
        </div>
      )}
      {mcqs.map((mcq, qi) => {
        const selected = answers[mcq.id];
        const correct = mcq.correctAnswer ?? -1;
        const answeredCorrectly = submitted && selected === correct;
        const answeredWrong =
          submitted && selected !== undefined && selected !== correct;

        return (
          <div key={mcq.id} className="space-y-3">
            <p className="text-sm font-medium text-foreground">
              <span className="text-muted mr-2">Q{qi + 1}.</span>
              {mcq.question}
            </p>

            <ul className="space-y-2">
              {mcq.options.map((option, idx) => {
                const letter =
                  idx < 26 ? String.fromCharCode(65 + idx) : String(idx + 1);
                let cls = "border border-border text-foreground";
                if (submitted) {
                  if (idx === correct) {
                    cls =
                      "border-green-500 bg-green-500/10 text-green-700 dark:text-green-400";
                  } else if (idx === selected) {
                    cls =
                      "border-red-500 bg-red-500/10 text-red-700 dark:text-red-400";
                  } else {
                    cls = "border-border text-muted opacity-60";
                  }
                } else if (idx === selected) {
                  cls = "border-primary bg-primary/10 text-primary";
                }
                return (
                  <li key={idx}>
                    <button
                      onClick={() => handleSelect(mcq.id, idx)}
                      disabled={submitted}
                      className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm text-left transition-colors ${cls} ${!submitted ? "hover:border-primary/50" : ""}`}
                    >
                      <span className="shrink-0 w-5 h-5 rounded-full border border-current flex items-center justify-center text-xs font-bold">
                        {letter}
                      </span>
                      {option}
                      {submitted && idx === correct && (
                        <CheckCircle className="w-4 h-4 ml-auto shrink-0" />
                      )}
                      {submitted && idx === selected && idx !== correct && (
                        <XCircle className="w-4 h-4 ml-auto shrink-0" />
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>

            {}
            {submitted && mcq.explanation && (
              <div
                className={`flex gap-2.5 p-3 rounded-lg text-sm ${
                  answeredCorrectly
                    ? "bg-green-500/10 border border-green-500/30 text-green-700 dark:text-green-400"
                    : "bg-amber-500/10 border border-amber-500/30 text-amber-700 dark:text-amber-400"
                }`}
              >
                <span className="shrink-0 font-semibold">
                  {answeredCorrectly ? "✓" : "→"}
                </span>
                <span>{mcq.explanation}</span>
              </div>
            )}

            {}
            {submitted && answeredWrong && !mcq.explanation && correct >= 0 && (
              <p className="text-xs text-muted pl-1">
                Correct answer:{" "}
                <span className="font-medium text-green-500">
                  {mcq.options[correct]}
                </span>
              </p>
            )}
          </div>
        );
      })}

      {!submitted ? (
        <button
          onClick={handleSubmit}
          disabled={!allAnswered}
          className="px-6 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:bg-primary/90 transition-colors"
        >
          Submit Answers
        </button>
      ) : (
        <div className="flex items-center gap-4 border-t border-border pt-4">
          {allCorrect ? (
            <p className="text-sm font-medium text-green-500">
              All correct! Well done.
            </p>
          ) : (
            <p className="text-sm text-muted">
              Score:{" "}
              <span className="font-semibold text-foreground">
                {score}/{total}
              </span>
            </p>
          )}
          <button
            onClick={() => {
              setAnswers({});
              setSubmitted(false);
              setSessionScore(null);
            }}
            className="text-xs text-primary hover:underline ml-auto"
          >
            Try Again
          </button>
        </div>
      )}
    </div>
  );
}

const isMac = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform);
const submitShortcut = isMac ? "⌘ + Enter" : "Ctrl + Enter";

function Avatar({ initials, size = "sm" }: { initials: string; size?: "sm" | "md" }) {
  const cls = size === "md" ? "w-9 h-9 text-sm" : "w-7 h-7 text-xs";
  return (
    <div className={`${cls} rounded-full bg-primary/15 text-primary font-semibold flex items-center justify-center shrink-0`}>
      {initials}
    </div>
  );
}

function timeAgo(dateStr: string): string {
  const diff = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000);
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(dateStr).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

function LectureThread({ lessonId, cohortSlug }: { lessonId: number; cohortSlug: string }) {
  const [open, setOpen] = useState(true);
  const [posts, setPosts] = useState<LessonPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [postContent, setPostContent] = useState("");
  const [posting, setPosting] = useState(false);
  const [expandedReplies, setExpandedReplies] = useState<Set<number>>(new Set());
  const [replyingTo, setReplyingTo] = useState<number | null>(null);
  const [replyContent, setReplyContent] = useState("");
  const [replying, setReplying] = useState(false);

  useEffect(() => {
    setLoading(true);
    api.getDiscussion(cohortSlug, lessonId)
      .then((r) => setPosts(r.posts))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [lessonId, cohortSlug]);

  const toggleReplies = (postId: number) => {
    setExpandedReplies((prev) => {
      const next = new Set(prev);
      if (next.has(postId)) next.delete(postId);
      else next.add(postId);
      return next;
    });
  };

  const handlePost = async () => {
    if (!postContent.trim()) return;
    setPosting(true);
    try {
      const { post } = await api.createPost(cohortSlug, lessonId, postContent.trim());
      setPosts((prev) => [post, ...prev]);
      setPostContent("");
    } finally {
      setPosting(false);
    }
  };

  const handleDeletePost = async (postId: number) => {
    await api.deletePost(cohortSlug, lessonId, postId);
    setPosts((prev) => prev.filter((p) => p.id !== postId));
  };

  const handleUpvote = async (postId: number) => {
    const { upvoted, upvoteCount } = await api.upvotePost(cohortSlug, lessonId, postId);
    setPosts((prev) =>
      prev.map((p) => p.id === postId ? { ...p, hasUpvoted: upvoted, upvoteCount } : p)
    );
  };

  const handleReply = async (postId: number) => {
    if (!replyContent.trim()) return;
    setReplying(true);
    try {
      const { reply } = await api.createReply(cohortSlug, lessonId, postId, replyContent.trim());
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? { ...p, replies: [...p.replies, reply], replyCount: p.replyCount + 1 }
            : p
        )
      );
      setExpandedReplies((prev) => new Set([...prev, postId]));
      setReplyingTo(null);
      setReplyContent("");
    } finally {
      setReplying(false);
    }
  };

  const handleDeleteReply = async (postId: number, replyId: number) => {
    await api.deleteReply(cohortSlug, lessonId, postId, replyId);
    setPosts((prev) =>
      prev.map((p) =>
        p.id === postId
          ? { ...p, replies: p.replies.filter((r) => r.id !== replyId), replyCount: p.replyCount - 1 }
          : p
      )
    );
  };

  return (
    <div>
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-2 mb-4 group"
      >
        <MessageSquare className="w-4 h-4 text-foreground" />
        <span className="text-base font-semibold text-foreground">Lecture Thread</span>
        {posts.length > 0 && (
          <span className="text-xs font-normal text-muted">({posts.length})</span>
        )}
        {open ? (
          <ChevronUp className="w-4 h-4 text-muted ml-auto group-hover:text-foreground transition-colors" />
        ) : (
          <ChevronDown className="w-4 h-4 text-muted ml-auto group-hover:text-foreground transition-colors" />
        )}
      </button>

      {open && (
        <>
          {/* Composer */}
          <div className="rounded-lg border border-border bg-surface-1 p-4 mb-6">
            <textarea
              value={postContent}
              onChange={(e) => setPostContent(e.target.value)}
              placeholder="Ask a question or share a thought about this lesson…"
              rows={3}
              className="w-full text-sm bg-background border border-border rounded-md px-3 py-2 text-foreground placeholder:text-muted resize-none focus:outline-none focus:ring-1 focus:ring-primary"
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handlePost();
              }}
            />
            <div className="flex items-center justify-between mt-2">
              <span className="text-xs text-muted">{submitShortcut} to post</span>
              <button
                onClick={handlePost}
                disabled={!postContent.trim() || posting}
                className="flex items-center gap-1.5 text-xs font-medium bg-primary text-white px-3 py-1.5 rounded-md disabled:opacity-50 hover:bg-primary/90 transition-colors"
              >
                {posting ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                Post
              </button>
            </div>
          </div>

          {/* Posts list */}
          <div className="relative rounded-lg border border-border bg-surface-2/30">
            <div className="max-h-[350px] overflow-y-auto overflow-x-hidden">
              {loading ? (
                <div className="flex items-center justify-center py-10 px-4">
                  <Loader2 className="w-5 h-5 animate-spin text-muted" />
                </div>
              ) : posts.length === 0 ? (
                <div className="text-center py-10 px-4 text-muted text-sm">
                  <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-30" />
                  No posts yet. Be the first to start the discussion!
                </div>
              ) : (
                <div className="space-y-4 p-4">
                {posts.map((post) => {
                const repliesOpen = expandedReplies.has(post.id);
                return (
                  <div key={post.id} className="rounded-lg border border-border bg-surface-1 overflow-hidden">
                    <div className="p-4">
                      <div className="flex items-start gap-3">
                        <Avatar initials={post.authorInitials} size="md" />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 flex-wrap mb-1">
                            <span className="text-sm font-medium text-foreground">{post.authorName}</span>
                            {post.isPinned && (
                              <span className="flex items-center gap-0.5 text-[10px] font-semibold text-amber-600 dark:text-amber-400 bg-amber-500/10 px-1.5 py-0.5 rounded">
                                <Pin className="w-2.5 h-2.5" /> Pinned
                              </span>
                            )}
                            <span className="text-xs text-muted ml-auto">{timeAgo(post.createdAt)}</span>
                          </div>
                          <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap break-words">{post.content}</p>
                        </div>
                      </div>

                      {/* Actions row */}
                      <div className="flex items-center gap-4 mt-3 ml-12">
                        <button
                          onClick={() => handleUpvote(post.id)}
                          className={`flex items-center gap-1 text-xs transition-colors ${
                            post.hasUpvoted ? "text-primary font-semibold" : "text-muted hover:text-foreground"
                          }`}
                        >
                          <ThumbsUp className="w-3.5 h-3.5" />
                          {post.upvoteCount > 0 && post.upvoteCount}
                        </button>

                        <button
                          onClick={() => {
                            if (replyingTo === post.id) { setReplyingTo(null); setReplyContent(""); }
                            else { setReplyingTo(post.id); setReplyContent(""); }
                          }}
                          className="flex items-center gap-1 text-xs text-muted hover:text-foreground transition-colors"
                        >
                          <MessageSquare className="w-3.5 h-3.5" />
                          Reply
                        </button>

                        {post.replyCount > 0 && (
                          <button
                            onClick={() => toggleReplies(post.id)}
                            className="flex items-center gap-1 text-xs text-muted hover:text-foreground transition-colors"
                          >
                            {repliesOpen ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                            {post.replyCount} {post.replyCount === 1 ? "reply" : "replies"}
                          </button>
                        )}

                        {post.isOwn && (
                          <button
                            onClick={() => handleDeletePost(post.id)}
                            className="ml-auto flex items-center gap-1 text-xs text-muted hover:text-red-500 transition-colors"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Inline reply composer */}
                    {replyingTo === post.id && (
                      <div className="px-4 pb-4 border-t border-border pt-3 bg-surface-2/50">
                        <textarea
                          autoFocus
                          value={replyContent}
                          onChange={(e) => setReplyContent(e.target.value)}
                          placeholder="Write a reply…"
                          rows={2}
                          className="w-full text-sm bg-background border border-border rounded-md px-3 py-2 text-foreground placeholder:text-muted resize-none focus:outline-none focus:ring-1 focus:ring-primary"
                          onKeyDown={(e) => {
                            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleReply(post.id);
                            if (e.key === "Escape") { setReplyingTo(null); setReplyContent(""); }
                          }}
                        />
                        <div className="flex gap-2 justify-end mt-1.5">
                          <button
                            onClick={() => { setReplyingTo(null); setReplyContent(""); }}
                            className="text-xs text-muted hover:text-foreground px-2 py-1 rounded border border-border"
                          >
                            Cancel
                          </button>
                          <button
                            onClick={() => handleReply(post.id)}
                            disabled={!replyContent.trim() || replying}
                            className="flex items-center gap-1 text-xs font-medium bg-primary text-white px-3 py-1 rounded disabled:opacity-50"
                          >
                            {replying ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                            Reply
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Replies */}
                    {repliesOpen && post.replies.length > 0 && (
                      <div className="border-t border-border divide-y divide-border/60">
                        {post.replies.map((reply) => (
                          <div key={reply.id} className="px-4 py-3 pl-14 bg-surface-2/30 group">
                            <div className="flex items-start gap-2">
                              <Avatar initials={reply.authorInitials} />
                              <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-2 mb-0.5 flex-wrap">
                                  <span className="text-xs font-medium text-foreground">{reply.authorName}</span>
                                  <span className="text-xs text-muted">{timeAgo(reply.createdAt)}</span>
                                  {reply.isOwn && (
                                    <button
                                      onClick={() => handleDeleteReply(post.id, reply.id)}
                                      className="ml-auto opacity-0 group-hover:opacity-100 text-muted hover:text-red-500 transition-all"
                                    >
                                      <Trash2 className="w-3 h-3" />
                                    </button>
                                  )}
                                </div>
                                <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap break-words">{reply.content}</p>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
              </div>
            )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function LessonContent({
  lesson,
  cohortSlug,
  onLessonComplete,
}: {
  lesson: CurriculumLesson;
  cohortSlug: string;
  onLessonComplete?: () => void;
}) {
  const showVideo = !!lesson.video;
  const showNotes = !!(lesson.notes && lesson.notes.length > 0);
  const showMCQ = !!(lesson.mcqs && lesson.mcqs.length > 0);
  const showEmbeds = !!(lesson.embeds && lesson.embeds.length > 0);

  const playerRef = useRef<VideoPlayerRef>(null);
  const [videoNotes, setVideoNotes] = useState<VideoNote[]>([]);
  const [addingNote, setAddingNote] = useState(false);
  const [noteTimestamp, setNoteTimestamp] = useState(0);
  const [noteContent, setNoteContent] = useState("");
  const [noteSaving, setNoteSaving] = useState(false);
  const [mcqAttempt, setMcqAttempt] = useState<{ score: number; total: number } | null>(null);

  useEffect(() => {
    if (!showVideo) return;
    api.getLessonNotes(cohortSlug, lesson.id)
      .then((r) => setVideoNotes(r.notes))
      .catch(() => {});
  }, [lesson.id, cohortSlug, showVideo]);

  useEffect(() => {
    if (!showMCQ) return;
    api.getLessonMCQAttempt(cohortSlug, lesson.id)
      .then((attempt) => setMcqAttempt(attempt))
      .catch(() => {});
  }, [lesson.id, cohortSlug, showMCQ]);

  const handleAddNote = () => {
    const t = playerRef.current?.getCurrentTime() ?? 0;
    setNoteTimestamp(t);
    setNoteContent("");
    setAddingNote(true);
  };

  const handleSaveNote = async () => {
    if (!noteContent.trim()) return;
    setNoteSaving(true);
    try {
      const { note } = await api.createLessonNote(cohortSlug, lesson.id, noteContent.trim(), noteTimestamp);
      setVideoNotes((prev) => [...prev, note].sort((a, b) => a.timestamp - b.timestamp));
      setAddingNote(false);
      setNoteContent("");
    } finally {
      setNoteSaving(false);
    }
  };

  const handleDeleteNote = async (noteId: number) => {
    await api.deleteLessonNote(cohortSlug, lesson.id, noteId);
    setVideoNotes((prev) => prev.filter((n) => n.id !== noteId));
  };

  const handleSeekToNote = (timestamp: number) => {
    playerRef.current?.seekTo(timestamp);
  };

  return (
    <div className="space-y-8 select-none">
      {/* Lesson title + Add Note button */}
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-foreground leading-tight">
            {lesson.title}
          </h1>
          {lesson.description && (
            <p className="text-muted text-sm mt-1">{lesson.description}</p>
          )}
        </div>
        {showVideo && !addingNote && (
          <button
            onClick={handleAddNote}
            className="flex items-center gap-1.5 text-sm font-medium border border-border rounded-lg px-3 py-2 text-foreground hover:border-primary/60 hover:text-primary transition-colors shrink-0"
          >
            <PenLine className="w-4 h-4" />
            Add Note
          </button>
        )}
      </div>

      {showVideo && lesson.video && (
        <div className="space-y-3">
          {/* Video at full width */}
          <VideoPlayer
            ref={playerRef}
            videoUrl={lesson.video.videoUrl}
            thumbnailUrl={lesson.video.thumbnailUrl}
          />

          {/* Meta row */}
          {(lesson.video.instructorName || lesson.video.createdAt) && (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted pt-1 border-t border-border">
              {lesson.video.instructorName && (
                <>
                  <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center text-primary text-[10px] font-bold shrink-0">
                    {lesson.video.instructorName.charAt(0).toUpperCase()}
                  </div>
                  <span>
                    <span className="font-medium text-foreground">Instructor:</span>{" "}
                    {lesson.video.instructorName}
                  </span>
                </>
              )}
              {lesson.video.instructorName && lesson.video.createdAt && (
                <span className="text-border">·</span>
              )}
              {lesson.video.createdAt && (
                <span>
                  <span className="font-medium text-foreground">Uploaded:</span>{" "}
                  {new Date(lesson.video.createdAt).toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short",
                    year: "numeric",
                  })}
                </span>
              )}
            </div>
          )}

          {/* Inline note form */}
          {addingNote && (
            <div className="rounded-lg border border-primary/40 bg-surface-1 p-3 space-y-2">
              <p className="text-xs text-muted">
                Note at{" "}
                <span className="font-semibold text-primary">{formatTimestamp(noteTimestamp)}</span>
              </p>
              <textarea
                autoFocus
                value={noteContent}
                onChange={(e) => setNoteContent(e.target.value)}
                placeholder="Type your note…"
                rows={3}
                className="w-full text-sm bg-background border border-border rounded-md px-3 py-2 text-foreground placeholder:text-muted resize-none focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <div className="flex gap-2 justify-end">
                <button
                  onClick={() => setAddingNote(false)}
                  className="text-xs text-muted hover:text-foreground px-3 py-1.5 rounded-md border border-border"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveNote}
                  disabled={!noteContent.trim() || noteSaving}
                  className="text-xs font-medium bg-primary text-white px-3 py-1.5 rounded-md disabled:opacity-50 flex items-center gap-1"
                >
                  {noteSaving ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                  Save
                </button>
              </div>
            </div>
          )}

          {/* Notes panel */}
          {videoNotes.length > 0 && (
            <div className="rounded-lg border border-border bg-surface-1">
              <div className="flex items-center justify-between px-4 py-3 border-b border-border">
                <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                  <StickyNote className="w-4 h-4 text-primary" />
                  My Notes
                </h3>
                <span className="text-xs text-muted">{videoNotes.length}</span>
              </div>
              <ul className="divide-y divide-border">
                {videoNotes.map((note) => (
                  <li key={note.id} className="px-4 py-3 group hover:bg-surface-2 transition-colors">
                    <div className="flex items-start gap-2">
                      <button
                        onClick={() => handleSeekToNote(note.timestamp)}
                        className="shrink-0 text-[11px] font-mono font-semibold text-primary bg-primary/10 hover:bg-primary/20 rounded px-1.5 py-0.5 transition-colors mt-0.5"
                        title="Jump to this moment"
                      >
                        {formatTimestamp(note.timestamp)}
                      </button>
                      <p className="flex-1 text-sm text-foreground leading-snug break-words">{note.content}</p>
                      <button
                        onClick={() => handleDeleteNote(note.id)}
                        className="shrink-0 opacity-0 group-hover:opacity-100 text-muted hover:text-red-500 transition-all"
                        title="Delete note"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {showNotes && lesson.notes && (
        <div>
          <h2 className="text-base font-semibold text-foreground mb-3 flex items-center gap-2">
            <FileText className="w-4 h-4" /> Study Notes
          </h2>
          <NotesViewer notes={lesson.notes} />
        </div>
      )}

      {showEmbeds && lesson.embeds && <EmbedViewer embeds={lesson.embeds} />}

      {showMCQ && lesson.mcqs && (
        <div>
          <h2 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
            <HelpCircle className="w-4 h-4" /> Practice Questions
          </h2>
          <MCQQuiz
            mcqs={lesson.mcqs}
            lessonId={lesson.id}
            cohortSlug={cohortSlug}
            previousAttempt={mcqAttempt}
          />
        </div>
      )}

      <div className="border-t border-border pt-8">
        <Link
          to={`/cohort/${cohortSlug}/discussion?lesson=${lesson.id}`}
          className="flex items-center gap-3 w-full px-5 py-4 rounded-xl border border-border bg-surface-1 hover:bg-surface-2 hover:border-primary/40 transition-all group"
        >
          <MessageSquare className="w-5 h-5 text-primary shrink-0" />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-foreground">View lesson discussion</p>
            <p className="text-xs text-muted mt-0.5">Ask questions, share insights, see what others are saying</p>
          </div>
          <ArrowRight className="w-4 h-4 text-muted group-hover:text-primary group-hover:translate-x-0.5 transition-all shrink-0" />
        </Link>
      </div>
    </div>
  );
}

export default function CurriculumPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  const [curriculum, setCurriculum] = useState<CurriculumResponse | null>(null);
  const [currentLesson, setCurrentLesson] = useState<CurriculumLesson | null>(
    null,
  );

  const { isBlackedOut } = useScreenProtection({
    user,
    lessonId: currentLesson?.id ?? null,
    cohortSlug: slug,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [lessonLoading, setLessonLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  const lessonIdParam = searchParams.get("lesson");

  // Redirect unauthenticated users to signin, preserving destination
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/curriculum`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  // Fetch curriculum
  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    const load = async () => {
      try {
        const data = await api.getCurriculum(slug);
        if (!data.isEnrolled) {
          navigate(`/cohort/${slug}?enroll=true`);
          return;
        }
        setCurriculum(data);

        // Determine initial lesson
        const requestedId = lessonIdParam ? parseInt(lessonIdParam, 10) : null;
        const firstLesson = data.modules[0]?.lessons[0];
        const initialLesson = requestedId
          ? (findLesson(data.modules, requestedId) ?? firstLesson)
          : firstLesson;

        if (initialLesson) {
          loadLesson(slug, initialLesson.id, data);
        } else {
          setIsLoading(false);
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Failed to load curriculum",
        );
        setIsLoading(false);
      }
    };
    load();
  }, [isAuthenticated, slug]);

  const findLesson = (
    modules: CurriculumModule[],
    lessonId: number,
  ): CurriculumLesson | undefined => {
    for (const mod of modules) {
      const found = mod.lessons.find((l) => l.id === lessonId);
      if (found) return found;
    }
    return undefined;
  };

  const loadLesson = useCallback(
    async (
      cohortSlug: string,
      lessonId: number,
      curriculumData?: CurriculumResponse,
    ) => {
      setLessonLoading(true);
      try {
        const data = await api.getLesson(cohortSlug, lessonId);
        setCurrentLesson(data.lesson);
        setSearchParams({ lesson: String(lessonId) }, { replace: true });
      } catch {
        // Fall back to the lesson metadata we already have
        const meta = findLesson(
          (curriculumData ?? curriculum)?.modules ?? [],
          lessonId,
        );
        if (meta) setCurrentLesson(meta);
      } finally {
        setLessonLoading(false);
        setIsLoading(false);
      }
    },
    [curriculum, setSearchParams],
  );

  const handleSelectLesson = (lessonId: number) => {
    if (!slug) return;
    loadLesson(slug, lessonId);
  };

  const handleCompleteLesson = async (lessonId: number, completed: boolean) => {
        // Optimistic update — toggle immediately so the circle responds on click
    setCurriculum((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        modules: prev.modules.map((m) => ({
          ...m,
          lessons: m.lessons.map((l) =>
            l.id === lessonId ? { ...l, completed } : l,
          ),
        })),
      };
    });
    try {
      await api.updateLessonCompletion(lessonId, completed);
    } catch (err) {
      console.error(err);
      // Rollback on error

      setCurriculum((prev) => {
        if (!prev) return prev;

        return {
          ...prev,
          modules: prev.modules.map((m) => ({
            ...m,
            lessons: m.lessons.map((l) =>
              l.id === lessonId ? { ...l, completed: !completed } : l,
            ),
          })),
        };
      });
    }
  
  };

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center gap-4">
        <p className="text-red-500">{error}</p>
        <Link
          to="/dashboard"
          className="text-sm text-primary hover:underline flex items-center gap-1"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Dashboard
        </Link>
      </div>
    );
  }

  if (!curriculum) return null;

  const handleMobileLessonSelect = (lessonId: number) => {
    handleSelectLesson(lessonId);
    setMobileSidebarOpen(false);
  };

  const userName = user?.name ?? "Student";
  const userEmail = user?.email ?? "";

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Full-screen blackout overlay — shown when screen sharing / PrintScreen detected */}
      {isBlackedOut && (
        <div
          className="fixed inset-0 bg-black flex flex-col items-center justify-center gap-4 z-[9999]"
          aria-hidden="true"
        >
          <svg
            className="w-16 h-16 text-red-500"
            fill="none"
            stroke="currentColor"
            strokeWidth={1.5}
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15.75 10.5V6a3.75 3.75 0 1 0-7.5 0v4.5m11.356-1.993 1.263 12c.07.665-.45 1.243-1.119 1.243H4.25a1.125 1.125 0 0 1-1.12-1.243l1.264-12A1.125 1.125 0 0 1 5.513 7.5h12.974c.576 0 1.059.435 1.119 1.007Z"
            />
          </svg>
          <p className="text-white text-xl font-semibold">
            Recording Not Permitted
          </p>
          <p className="text-white/50 text-sm">
            Screen capture has been detected. Content is protected.
          </p>
        </div>
      )}

      {/* ── Top Navigation ── */}
      <TopNav
        slug={curriculum.cohort.slug}
        onMobileSidebarToggle={() => setMobileSidebarOpen(true)}
      />

      {/* Mobile Sidebar Overlay */}
      {mobileSidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/60"
            onClick={() => setMobileSidebarOpen(false)}
          />
          {/* Drawer */}
          <div className="absolute left-0 top-0 bottom-0 w-80 max-w-[85vw] bg-surface-1 flex flex-col shadow-2xl">
            <div className="flex items-center justify-between p-4 border-b border-border">
              <p className="text-xs font-semibold text-muted uppercase tracking-wider">
                Course Content
              </p>
              <button
                onClick={() => setMobileSidebarOpen(false)}
                className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
              >
                <XIcon className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <Sidebar
                modules={curriculum.modules}
                currentLessonId={currentLesson?.id ?? null}
                onSelectLesson={handleSelectLesson}
                onCompleteLesson={handleCompleteLesson}
              />
            </div>
          </div>
        </div>
      )}

      {/* Main Layout */}
      <div className="flex flex-1 overflow-hidden">
        {/* Desktop Sidebar */}
        <aside className="w-72 shrink-0 hidden lg:block overflow-hidden">
          <Sidebar
            modules={curriculum.modules}
            currentLessonId={currentLesson?.id ?? null}
            onSelectLesson={handleSelectLesson}
            onCompleteLesson={handleCompleteLesson}
          />
        </aside>

        {/* Content */}
        <main className="flex-1 overflow-y-auto">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 py-6 sm:py-8">
            {lessonLoading ? (
              <div className="flex items-center justify-center py-24">
                <Loader2 className="w-6 h-6 animate-spin text-primary" />
              </div>
            ) : currentLesson ? (
              <LessonContent
                lesson={currentLesson}
                cohortSlug={slug!}
                onLessonComplete={() => {}}
              />
            ) : (
              <div className="flex flex-col items-center justify-center py-24 text-center">
                <BookOpen className="w-12 h-12 text-muted mb-4" />
                <h2 className="text-lg font-semibold text-foreground mb-2">
                  No lessons yet
                </h2>
                <p className="text-muted text-sm">
                  This course has no published content yet. Check back soon!
                </p>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
