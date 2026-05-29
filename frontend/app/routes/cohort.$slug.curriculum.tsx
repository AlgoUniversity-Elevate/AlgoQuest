import { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate, useSearchParams, Link } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type CurriculumModule, type CurriculumLesson, type CurriculumMCQ, type CurriculumResponse, type CurriculumEmbed } from "~/lib/api";
import type { Route } from "./+types/cohort.$slug.curriculum";
import {
  Play,
  FileText,
  HelpCircle,
  Layers,
  ChevronDown,
  ChevronRight,
  Download,
  CheckCircle,
  XCircle,
  Loader2,
  BookOpen,
  ArrowLeft,
  Eye,
  EyeOff,
  ExternalLink,
  Menu,
  X as XIcon,
} from "lucide-react";

export async function loader({ params }: Route.LoaderArgs) {
  try {
    const response = await api.getCohortBySlug(params.slug);
    return { cohortName: response.cohort.name };
  } catch {
    return { cohortName: null };
  }
}

export function meta({ data }: Route.MetaArgs) {
  const name = data?.cohortName;
  return [{ title: name ? `${name} | Curriculum | AlgoUniversity` : "Curriculum | AlgoUniversity" }];
}



function LessonIcon({ type, className = "w-4 h-4" }: { type: string; className?: string }) {
  switch (type) {
    case "video": return <Play className={className} />;
    case "notes": return <FileText className={className} />;
    case "mcq": return <HelpCircle className={className} />;
    default: return <Layers className={className} />;
  }
}



function Sidebar({
  modules,
  currentLessonId,
  onSelectLesson,
}: {
  modules: CurriculumModule[];
  currentLessonId: number | null;
  onSelectLesson: (lessonId: number) => void;
}) {
  const [collapsed, setCollapsed] = useState<Record<number, boolean>>({});

  const toggle = (moduleId: number) =>
    setCollapsed((prev) => ({ ...prev, [moduleId]: !prev[moduleId] }));

  return (
    <nav className="h-full overflow-y-auto bg-surface-1 flex flex-col">
      <div className="p-4 border-b border-border">
        <p className="text-xs font-semibold text-muted uppercase tracking-wider">Course Content</p>
      </div>
      <div className="flex-1 overflow-y-auto">
        {modules.map((mod) => {
          const isOpen = !collapsed[mod.id];
          return (
            <div key={mod.id} className="border-b border-border">
              <button
                onClick={() => toggle(mod.id)}
                className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-surface-2 transition-colors"
              >
                <span className="flex-1 min-w-0">
                  <span className="text-sm font-medium text-foreground line-clamp-2">{mod.title}</span>
                  {mod.batches.length > 0 && (
                    <span className="flex flex-wrap gap-1 mt-1">
                      {mod.batches.map((b) => (
                        <span key={b.id} className="text-[10px] font-semibold text-primary/80 uppercase tracking-wide bg-primary/10 px-1.5 py-0.5 rounded">
                          {b.name}
                        </span>
                      ))}
                    </span>
                  )}
                </span>
                {isOpen ? (
                  <ChevronDown className="w-4 h-4 text-muted shrink-0 ml-2" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-muted shrink-0 ml-2" />
                )}
              </button>
              {isOpen && (
                <ul>
                  {mod.lessons.map((lesson) => {
                    const isActive = lesson.id === currentLessonId;
                    const isLocked = !lesson.isFreePreview && !("video" in lesson || "notes" in lesson || "mcqs" in lesson);
                    return (
                      <li key={lesson.id}>
                        <button
                          onClick={() => !isLocked && onSelectLesson(lesson.id)}
                          disabled={isLocked}
                          className={[
                            "w-full flex items-center gap-3 px-5 py-2.5 text-left transition-colors text-sm",
                            isActive
                              ? "bg-primary/10 text-primary font-medium"
                              : "text-muted hover:bg-surface-2 hover:text-foreground",
                            isLocked ? "opacity-50 cursor-not-allowed" : "cursor-pointer",
                          ].join(" ")}
                        >
                          <LessonIcon type={lesson.lessonType} className="w-3.5 h-3.5 shrink-0" />
                          <span className="line-clamp-2">{lesson.title}</span>
                        </button>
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


function getYouTubeEmbedUrl(url: string): string | null {
  // Matches: youtube.com/watch?v=ID, youtu.be/ID, youtube.com/embed/ID
  const patterns = [
    /[?&]v=([^&#]+)/,
    /youtu\.be\/([^?&#]+)/,
    /youtube\.com\/embed\/([^?&#]+)/,
  ];
  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) return `https://www.youtube.com/embed/${match[1]}`;
  }
  return null;
}

function VideoPlayer({ videoUrl, thumbnailUrl }: { videoUrl: string; thumbnailUrl?: string }) {
  const youtubeEmbedUrl = getYouTubeEmbedUrl(videoUrl);

  if (youtubeEmbedUrl) {
    return (
      <div className="aspect-video w-full rounded-lg overflow-hidden bg-black">
        <iframe
          src={youtubeEmbedUrl}
          className="w-full h-full"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowFullScreen
          title="Video lesson"
        />
      </div>
    );
  }

  return (
    <div className="aspect-video w-full bg-black rounded-lg overflow-hidden">
      <video
        src={videoUrl}
        poster={thumbnailUrl || undefined}
        controls
        className="w-full h-full"
      />
    </div>
  );
}


function getGoogleDocsViewerUrl(fileUrl: string): string {
  return `https://docs.google.com/viewer?url=${encodeURIComponent(fileUrl)}&embedded=true`;
}

function NotesViewer({ notes }: { notes: NonNullable<CurriculumLesson["notes"]> }) {
  const [previewId, setPreviewId] = useState<number | null>(null);

  if (notes.length === 0) {
    return <p className="text-muted text-sm">No notes attached to this lesson.</p>;
  }

  return (
    <ul className="space-y-3">
      {notes.map((note) => {
        const isOpen = previewId === note.id;
        const hasFile = !!note.fileUrl && note.fileUrl.length > 1;
        const canPreview = hasFile && note.fileType !== "other";
        return (
          <li key={note.id} className="rounded-lg border border-border bg-surface-1 overflow-hidden">
            {/* Row */}
            <div className="flex items-start justify-between gap-3 p-4">
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="w-5 h-5 text-primary shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">{note.title}</p>
                  <p className="text-xs text-muted uppercase">{note.fileType} · {note.fileSizeDisplay}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                {canPreview && (
                  <button
                    onClick={() => setPreviewId(isOpen ? null : note.id)}
                    className="flex items-center gap-1.5 text-xs text-muted hover:text-foreground transition-colors"
                  >
                    {isOpen
                      ? <><EyeOff className="w-3.5 h-3.5" /> Close</>
                      : <><Eye className="w-3.5 h-3.5" /> Preview</>
                    }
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
            <p className="text-sm font-medium text-foreground mb-2">{embed.title}</p>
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


function MCQQuiz({ mcqs }: { mcqs: CurriculumMCQ[] }) {
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [submitted, setSubmitted] = useState(false);

  const handleSelect = (mcqId: number, optionIndex: number) => {
    if (submitted) return;
    setAnswers((prev) => ({ ...prev, [mcqId]: optionIndex }));
  };

  const allAnswered = mcqs.every((q) => answers[q.id] !== undefined);
  const score = mcqs.filter((q) => answers[q.id] === q.correctAnswer).length;
  const allCorrect = submitted && score === mcqs.length;

  if (mcqs.length === 0) {
    return <p className="text-muted text-sm">No questions in this lesson.</p>;
  }

  return (
    <div className="space-y-8">
      {mcqs.map((mcq, qi) => {
        const selected = answers[mcq.id];
        const correct = mcq.correctAnswer ?? -1;
        const answeredCorrectly = submitted && selected === correct;
        const answeredWrong = submitted && selected !== undefined && selected !== correct;

        return (
          <div key={mcq.id} className="space-y-3">
            <p className="text-sm font-medium text-foreground">
              <span className="text-muted mr-2">Q{qi + 1}.</span>
              {mcq.question}
            </p>

            <ul className="space-y-2">
              {mcq.options.map((option, idx) => {
                const letter = idx < 26 ? String.fromCharCode(65 + idx) : String(idx + 1);
                let cls = "border border-border text-foreground";
                if (submitted) {
                  if (idx === correct) {
                    cls = "border-green-500 bg-green-500/10 text-green-700 dark:text-green-400";
                  } else if (idx === selected) {
                    cls = "border-red-500 bg-red-500/10 text-red-700 dark:text-red-400";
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
              <div className={`flex gap-2.5 p-3 rounded-lg text-sm ${
                answeredCorrectly
                  ? "bg-green-500/10 border border-green-500/30 text-green-700 dark:text-green-400"
                  : "bg-amber-500/10 border border-amber-500/30 text-amber-700 dark:text-amber-400"
              }`}>
                <span className="shrink-0 font-semibold">
                  {answeredCorrectly ? "✓" : "→"}
                </span>
                <span>{mcq.explanation}</span>
              </div>
            )}

            {}
            {submitted && answeredWrong && !mcq.explanation && correct >= 0 && (
              <p className="text-xs text-muted pl-1">
                Correct answer: <span className="font-medium text-green-500">{mcq.options[correct]}</span>
              </p>
            )}
          </div>
        );
      })}

      {!submitted ? (
        <button
          onClick={() => setSubmitted(true)}
          disabled={!allAnswered}
          className="px-6 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:bg-primary/90 transition-colors"
        >
          Submit Answers
        </button>
      ) : (
        <div className="flex items-center gap-4 border-t border-border pt-4">
          {allCorrect ? (
            <p className="text-sm font-medium text-green-500">All correct! Well done.</p>
          ) : (
            <p className="text-sm text-muted">
              Score: <span className="font-semibold text-foreground">{score}/{mcqs.length}</span>
            </p>
          )}
          <button
            onClick={() => { setAnswers({}); setSubmitted(false); }}
            className="text-xs text-primary hover:underline ml-auto"
          >
            Try Again
          </button>
        </div>
      )}
    </div>
  );
}



function LessonContent({ lesson }: { lesson: CurriculumLesson }) {

  const showVideo = !!lesson.video;
  const showNotes = !!(lesson.notes && lesson.notes.length > 0);
  const showMCQ = !!(lesson.mcqs && lesson.mcqs.length > 0);
  const showEmbeds = !!(lesson.embeds && lesson.embeds.length > 0);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground mb-1">{lesson.title}</h1>
        {lesson.description && (
          <p className="text-muted text-sm">{lesson.description}</p>
        )}
      </div>

      {showVideo && lesson.video && (
        <div className="space-y-3">
          <VideoPlayer videoUrl={lesson.video.videoUrl} thumbnailUrl={lesson.video.thumbnailUrl} />
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
            {lesson.video.instructorName && (
              <span>
                <span className="font-medium text-foreground">Instructor:</span>{" "}
                {lesson.video.instructorName}
              </span>
            )}
            {lesson.video.createdAt && (
              <span>
                <span className="font-medium text-foreground">Uploaded:</span>{" "}
                {new Date(lesson.video.createdAt).toLocaleDateString("en-IN", {
                  day: "2-digit",
                  month: "short",
                  year: "numeric",
                })}{" "}
                at{" "}
                {new Date(lesson.video.createdAt).toLocaleTimeString("en-IN", {
                  hour: "2-digit",
                  minute: "2-digit",
                  hour12: true,
                })}
              </span>
            )}
          </div>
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

      {showEmbeds && lesson.embeds && (
        <EmbedViewer embeds={lesson.embeds} />
      )}

      {showMCQ && lesson.mcqs && (
        <div>
          <h2 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
            <HelpCircle className="w-4 h-4" /> Practice Questions
          </h2>
          <MCQQuiz mcqs={lesson.mcqs} />
        </div>
      )}
    </div>
  );
}



export default function CurriculumPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [curriculum, setCurriculum] = useState<CurriculumResponse | null>(null);
  const [currentLesson, setCurrentLesson] = useState<CurriculumLesson | null>(null);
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
          ? findLesson(data.modules, requestedId) ?? firstLesson
          : firstLesson;

        if (initialLesson) {
          loadLesson(slug, initialLesson.id, data);
        } else {
          setIsLoading(false);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load curriculum");
        setIsLoading(false);
      }
    };
    load();

  }, [isAuthenticated, slug]);

  const findLesson = (modules: CurriculumModule[], lessonId: number): CurriculumLesson | undefined => {
    for (const mod of modules) {
      const found = mod.lessons.find((l) => l.id === lessonId);
      if (found) return found;
    }
    return undefined;
  };

  const loadLesson = useCallback(async (cohortSlug: string, lessonId: number, curriculumData?: CurriculumResponse) => {
    setLessonLoading(true);
    try {
      const data = await api.getLesson(cohortSlug, lessonId);
      setCurrentLesson(data.lesson);
      setSearchParams({ lesson: String(lessonId) }, { replace: true });
    } catch {
      // Fall back to the lesson metadata we already have
      const meta = findLesson((curriculumData ?? curriculum)?.modules ?? [], lessonId);
      if (meta) setCurrentLesson(meta);
    } finally {
      setLessonLoading(false);
      setIsLoading(false);
    }
  }, [curriculum, setSearchParams]);

  const handleSelectLesson = (lessonId: number) => {
    if (!slug) return;
    loadLesson(slug, lessonId);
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
        <Link to="/dashboard" className="text-sm text-primary hover:underline flex items-center gap-1">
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

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="bg-surface-1 border-b border-border h-14 flex items-center px-4 gap-3 shrink-0 z-10">
        {/* Mobile sidebar toggle */}
        <button
          onClick={() => setMobileSidebarOpen(true)}
          className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
          aria-label="Open course content"
        >
          <Menu className="w-5 h-5" />
        </button>

        <Link to="/dashboard" className="flex items-center gap-1.5 text-sm text-muted hover:text-foreground transition-colors">
          <ArrowLeft className="w-4 h-4" />
          <span className="hidden sm:inline">Dashboard</span>
        </Link>
        <div className="w-px h-5 bg-border" />
        <div className="flex items-center gap-2 min-w-0">
          <BookOpen className="w-4 h-4 text-primary shrink-0" />
          <span className="text-sm font-medium text-foreground truncate">{curriculum.cohort.name}</span>
        </div>
      </header>

      {/* Mobile Sidebar Overlay */}
      {mobileSidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          {/* Backdrop */}
          <div className="absolute inset-0 bg-black/60" onClick={() => setMobileSidebarOpen(false)} />
          {/* Drawer */}
          <div className="absolute left-0 top-0 bottom-0 w-80 max-w-[85vw] bg-surface-1 flex flex-col shadow-2xl">
            <div className="flex items-center justify-between p-4 border-b border-border">
              <p className="text-xs font-semibold text-muted uppercase tracking-wider">Course Content</p>
              <button onClick={() => setMobileSidebarOpen(false)} className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors">
                <XIcon className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <Sidebar
                modules={curriculum.modules}
                currentLessonId={currentLesson?.id ?? null}
                onSelectLesson={handleMobileLessonSelect}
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
              <LessonContent lesson={currentLesson} />
            ) : (
              <div className="flex flex-col items-center justify-center py-24 text-center">
                <BookOpen className="w-12 h-12 text-muted mb-4" />
                <h2 className="text-lg font-semibold text-foreground mb-2">No lessons yet</h2>
                <p className="text-muted text-sm">This course has no published content yet. Check back soon!</p>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
