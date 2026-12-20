// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { formatDuration } from "~/lib/utils";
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
  type LessonReply,
  type Flashcard,
  type GeneratedQuizQuestion,
  type GeneratedQuizAttempt,
  type QuizEvaluationResult,
} from "~/lib/api";
import {
  getResumePosition,
  isOutsideResumeTolerance,
  openWatermarkedPictureInPicture,
  supportsWatermarkedPictureInPicture,
} from "~/lib/videoPlayer";
import { useRecentLessons } from "~/hooks/useRecentLessons";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { useScreenProtection } from "~/hooks/useScreenProtection";
import { WatermarkOverlay } from "~/components/curriculum/WatermarkOverlay";
import { RoadmapView } from "~/components/roadmap/RoadmapView";
import { CohortPageNav, COHORT_TAB_CLASS } from "~/components/CohortPageNav";
import { Button } from "~/components/ui";
import { motion, AnimatePresence } from "motion/react";

import {
  Play,
  FileText,
  HelpCircle,
  Layers,
  ChevronDown,
  ChevronRight,
  ChevronLeft,
  // Download, // unused now that the download button is commented out below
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
  Bookmark,
  Lightbulb,
  Sparkles,
  Compass,
  ThumbsUp as ThumbsUpIcon,
  Brain,
  PanelLeft,
  GraduationCap,
  Map as MapIcon,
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
  onMobileSidebarToggle,
  bookmarkedLessonIds,
  onToggleBookmark,
}: {
  modules: CurriculumModule[];
  currentLessonId: number | null;
  onSelectLesson: (lessonId: number) => void;
  onCompleteLesson: (lessonId: number, completed: boolean) => void;
  onMobileSidebarToggle?: () => void;
  bookmarkedLessonIds?: Set<number>;
  onToggleBookmark?: (lessonId: number, e: React.MouseEvent) => void;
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
                  {mod.durationSeconds > 0 && (
                    <span className="block text-xs text-muted mt-1">
                      {formatDuration(mod.durationSeconds)}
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
                          <div className="flex items-start justify-between gap-2">
                            <p className={`text-sm leading-snug ${isActive ? "text-primary font-medium" : "text-foreground"}`}>
                              {lesson.title}
                            </p>
                            {onToggleBookmark && bookmarkedLessonIds && (
                              <button
                                onClick={(e) => onToggleBookmark(lesson.id, e)}
                                className={`shrink-0 p-1 -mt-0.5 -mr-1 rounded-full transition-colors ${
                                  bookmarkedLessonIds.has(lesson.id)
                                    ? "text-primary bg-primary/10 hover:bg-primary/20"
                                    : "text-muted hover:text-foreground hover:bg-surface-2"
                                }`}
                                title={bookmarkedLessonIds.has(lesson.id) ? "Remove bookmark" : "Bookmark"}
                              >
                                <Bookmark className={`w-3.5 h-3.5 transition-transform ${bookmarkedLessonIds.has(lesson.id) ? "fill-current scale-110" : ""}`} />
                              </button>
                            )}
                          </div>
                          <p className="flex items-center gap-1 text-xs text-muted mt-0.5">
                            <LessonIcon type={lesson.lessonType} className="w-3 h-3" />
                            <span className="capitalize">{lesson.lessonType}</span>
                            {(lesson.estimatedDurationSeconds ?? 0) > 0 && (
                              <>
                                <span className="mx-1">&#8226;</span>
                                <span>{formatDuration(lesson.estimatedDurationSeconds ?? 0)}</span>
                              </>
                            )}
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
  cohortSlug?: string;
  lessonId?: number;
  currentDuration?: number;
  onEnded?: () => void;
}>(function VideoPlayer({ videoUrl, thumbnailUrl, cohortSlug, lessonId, currentDuration, onEnded }, ref) {
  const { user } = useAuth();
  const youtubeVideoId = extractYouTubeId(videoUrl);
  const ytContainerRef  = useRef<HTMLDivElement>(null);
  const ytPlayerRef     = useRef<any>(null);
  const nativeVideoRef  = useRef<HTMLVideoElement>(null);
  // Ref for the outermost wrapper — used by our custom fullscreen button
  const videoWrapperRef = useRef<HTMLDivElement>(null);
  const pipWindowRef = useRef<Window | null>(null);
  const pipRestoreRef = useRef<(() => void) | null>(null);

  // Whether the YouTube video has ended (used to block end-screen suggestions)
  const [ytEnded, setYtEnded] = useState(false);
  // Whether we are currently in fullscreen
  const [isFullscreen, setIsFullscreen] = useState(false);
  // Whether the user has clicked the thumbnail to start the player
  const [started, setStarted] = useState(false);
  // Hides the black iframe until the player signals it's ready
  const [ytReady, setYtReady] = useState(false);
  const [supportsWatermarkedPip, setSupportsWatermarkedPip] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1);
  const [quality, setQuality] = useState("default");
  const [availableQualities, setAvailableQualities] = useState<string[]>(["default"]);
  const [autoPlayCancelled, setAutoPlayCancelled] = useState(false);
  const [autoPlaySeconds, setAutoPlaySeconds] = useState(10);
  const positionSaveRef = useRef<number | null>(null);
  const endedActionRef = useRef<number | null>(null);

  const watchPositionKey = lessonId ? `algoquest:watch-position:${lessonId}` : null;

  const readWatchPosition = useCallback((): number => {
    if (!watchPositionKey || typeof window === "undefined") return 0;
    const local = Number(window.localStorage.getItem(watchPositionKey) || 0);
    return Number.isFinite(local) ? local : 0;
  }, [watchPositionKey]);

  const saveWatchPosition = useCallback((position: number) => {
    if (!Number.isFinite(position) || position < 0) return;
    if (watchPositionKey && typeof window !== "undefined") {
      window.localStorage.setItem(watchPositionKey, String(Math.round(position)));
    }
    if (lessonId) {
      if (positionSaveRef.current) window.clearTimeout(positionSaveRef.current);
      positionSaveRef.current = window.setTimeout(() => {
        api.saveWatchPosition(lessonId, position).catch(() => {});
      }, 250);
    }
  }, [lessonId, watchPositionKey]);

  // Derive thumbnail: prefer backend-provided URL, fall back to YouTube's own image
  const effectiveThumbnail = youtubeVideoId
    ? (thumbnailUrl && thumbnailUrl.trim() !== ""
        ? thumbnailUrl
        : `https://img.youtube.com/vi/${youtubeVideoId}/maxresdefault.jpg`)
    : thumbnailUrl;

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
    setSupportsWatermarkedPip(supportsWatermarkedPictureInPicture());
    return () => {
      pipWindowRef.current?.close();
      pipRestoreRef.current?.();
    };
  }, []);

  // ── YouTube player lifecycle ──────────────────────────────────────────────
  // Only initialize the player after the user clicks the thumbnail.
  // This avoids an immediate iframe load and preserves the custom thumbnail.
  useEffect(() => {
    if (!youtubeVideoId || !started || !ytContainerRef.current) return;
    // Reset ready state whenever the lesson changes so the thumbnail
    // cover reappears while the new video initialises.
    setYtReady(false);
    let destroyed = false;
    let videoStartedTracked = false;
    loadYouTubeAPI().then(() => {
      if (destroyed || !ytContainerRef.current) return;
      ytPlayerRef.current = new (window as any).YT.Player(ytContainerRef.current, {
        videoId: youtubeVideoId,
        width: "100%",
        height: "100%",
        playerVars: {
          autoplay:       1, // start playback immediately after thumbnail click
          rel:            0, // limit related videos to same channel
          modestbranding: 1, // reduced YouTube branding
          iv_load_policy: 3, // hide annotations
          fs:             0, // disable YouTube's own fullscreen button
                             // → we provide our own button that fullscreens
                             //   the OUTER container so the canvas watermark
                             //   stays visible in fullscreen
        },
        events: {
          onReady: (event: any) => {
            setYtReady(true);
            const duration = event.target?.getDuration?.() ?? 0;
            if (duration > 0 && cohortSlug && lessonId && Math.abs(duration - (currentDuration ?? 0)) > 5) {
              api.syncVideoDuration(cohortSlug, lessonId, Math.round(duration)).catch(() => {});
            }
            const localPosition = readWatchPosition();
            const localResumePosition = getResumePosition(localPosition, 0, duration);
            if (localResumePosition !== null && isOutsideResumeTolerance(event.target.getCurrentTime?.() ?? 0, localResumePosition)) {
              event.target.seekTo(localResumePosition, true);
            }
            if (lessonId) {
              api.getWatchPosition(lessonId).then(({ positionSeconds }) => {
                const resumePosition = getResumePosition(localPosition, positionSeconds, duration);
                if (resumePosition !== null && isOutsideResumeTolerance(event.target.getCurrentTime?.() ?? 0, resumePosition)) {
                  event.target.seekTo(resumePosition, true);
                }
              }).catch(() => {});
            }
            if (typeof event.target.setPlaybackRate === "function") {
              event.target.setPlaybackRate(playbackRate);
            }
            if (typeof event.target.getAvailableQualityLevels === "function") {
              setAvailableQualities(event.target.getAvailableQualityLevels() ?? ["default"]);
            }
          },
          onStateChange: (event: any) => {
            // YT.PlayerState: ENDED 0, PLAYING 1, PAUSED 2
            const videoProps = { lesson_id: lessonId, cohort_slug: cohortSlug, position_seconds: Math.round(event.target?.getCurrentTime?.() ?? 0), duration_seconds: Math.round(event.target?.getDuration?.() ?? 0) };
            const position = event.target?.getCurrentTime?.() ?? 0;
            if (event.data === 1 || event.data === 2) saveWatchPosition(position);
            if (event.data === 1 && !videoStartedTracked) {
              videoStartedTracked = true;
              track(AnalyticsEvent.LESSON_VIDEO_STARTED, videoProps);
            } else if (event.data === 2) {
              track(AnalyticsEvent.LESSON_VIDEO_PAUSED, videoProps);
            } else if (event.data === 0) {
              track(AnalyticsEvent.LESSON_VIDEO_COMPLETED, videoProps);
              saveWatchPosition(event.target?.getDuration?.() ?? position);
              setAutoPlayCancelled(false);
              setAutoPlaySeconds(10);
            }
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
    }, [youtubeVideoId, started]);
  // Reset player state when the video changes (user navigates to another lesson)
  useEffect(() => {
    setStarted(false);
    setYtEnded(false);
    setAutoPlayCancelled(false);
  }, [youtubeVideoId]);

  useEffect(() => {
    if (!ytEnded || !onEnded || autoPlayCancelled) return;
    if (endedActionRef.current) window.clearInterval(endedActionRef.current);
    endedActionRef.current = window.setInterval(() => {
      setAutoPlaySeconds((seconds) => {
        if (seconds <= 1) {
          if (endedActionRef.current) window.clearInterval(endedActionRef.current);
          endedActionRef.current = null;
          onEnded();
          return 0;
        }
        return seconds - 1;
      });
    }, 1000);
    return () => {
      if (endedActionRef.current) window.clearInterval(endedActionRef.current);
      endedActionRef.current = null;
    };
  }, [ytEnded, onEnded, autoPlayCancelled]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      if (target?.matches("input, textarea, select, [contenteditable='true']")) return;
      if (!youtubeVideoId && !nativeVideoRef.current) return;

      if (event.key === " ") {
        event.preventDefault();
        if (youtubeVideoId) {
          const state = ytPlayerRef.current?.getPlayerState?.();
          if (state === 1) ytPlayerRef.current?.pauseVideo?.();
          else ytPlayerRef.current?.playVideo?.();
        } else {
          if (nativeVideoRef.current?.paused) nativeVideoRef.current.play();
          else nativeVideoRef.current?.pause();
        }
      } else if (event.key.toLowerCase() === "k") {
        if (youtubeVideoId) {
          const state = ytPlayerRef.current?.getPlayerState?.();
          if (state === 1) ytPlayerRef.current?.pauseVideo?.();
          else ytPlayerRef.current?.playVideo?.();
        } else if (nativeVideoRef.current) {
          if (nativeVideoRef.current.paused) nativeVideoRef.current.play();
          else nativeVideoRef.current.pause();
        }
      } else if (event.key.toLowerCase() === "j") {
        event.preventDefault();
        const current = ytPlayerRef.current?.getCurrentTime?.() ?? nativeVideoRef.current?.currentTime ?? 0;
        if (youtubeVideoId) ytPlayerRef.current?.seekTo(Math.max(0, current - 10), true);
        else if (nativeVideoRef.current) nativeVideoRef.current.currentTime = Math.max(0, current - 10);
      } else if (event.key.toLowerCase() === "l") {
        event.preventDefault();
        const current = ytPlayerRef.current?.getCurrentTime?.() ?? nativeVideoRef.current?.currentTime ?? 0;
        if (youtubeVideoId) ytPlayerRef.current?.seekTo(current + 10, true);
        else if (nativeVideoRef.current) nativeVideoRef.current.currentTime = current + 10;
      } else if (event.key.toLowerCase() === "f") {
        event.preventDefault();
        const wrapper = videoWrapperRef.current;
        if (!wrapper) return;
        if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
        else wrapper.requestFullscreen().catch(() => {});
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [youtubeVideoId]);

  const changePlaybackRate = (rate: number) => {
    setPlaybackRate(rate);
    if (youtubeVideoId) ytPlayerRef.current?.setPlaybackRate?.(rate);
    else if (nativeVideoRef.current) nativeVideoRef.current.playbackRate = rate;
  };

  const changeQuality = (nextQuality: string) => {
    setQuality(nextQuality);
    ytPlayerRef.current?.setPlaybackQuality?.(nextQuality);
  };

  const togglePictureInPicture = async () => {
    const wrapper = videoWrapperRef.current;
    if (!wrapper) return;

    if (pipWindowRef.current) {
      pipWindowRef.current.close();
      pipRestoreRef.current?.();
      pipWindowRef.current = null;
      pipRestoreRef.current = null;
      return;
    }

    try {
      const session = await openWatermarkedPictureInPicture(wrapper);
      if (!session) return;
      pipWindowRef.current = session.window;
      pipRestoreRef.current = session.restore;
      session.window.addEventListener("pagehide", () => {
        session.restore();
        pipWindowRef.current = null;
        pipRestoreRef.current = null;
      }, { once: true });
    } catch (error) {
      console.error("Could not open watermarked picture-in-picture", error);
    }
  };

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
        {/* ── Thumbnail preview (shown before user clicks play) ── */}
        {!started && (
          <button
            id={`yt-thumb-play-${youtubeVideoId}`}
            aria-label="Play video"
            onClick={() => setStarted(true)}
            className="absolute inset-0 w-full h-full group focus:outline-none"
            style={{ zIndex: 20 }}
          >
            {/* Thumbnail image */}
            {effectiveThumbnail && (
              <img
                src={effectiveThumbnail}
                alt="Video thumbnail"
                className="w-full h-full object-cover"
                draggable={false}
                onContextMenu={blockContextMenu}
              />
            )}
            {/* Dark scrim so the play button pops */}
            <span className="absolute inset-0 bg-black/30 group-hover:bg-black/50 transition-colors duration-200" />
            {/* Centered play button */}
            <span className="absolute inset-0 flex items-center justify-center">
              <span
                className="
                  flex items-center justify-center
                  w-16 h-16 rounded-full
                  bg-white/90 group-hover:bg-white
                  shadow-2xl
                  scale-100 group-hover:scale-110
                  transition-all duration-200
                "
              >
                {/* Solid play triangle */}
                <svg
                  viewBox="0 0 24 24"
                  className="w-7 h-7 text-black ml-1"
                  fill="currentColor"
                  aria-hidden="true"
                >
                  <path d="M8 5v14l11-7z" />
                </svg>
              </span>
            </span>
          </button>
        )}
        {/* YouTube iframe injected here by the IFrame API (only after started) */}
        <div ref={ytContainerRef} className="w-full h-full" />

        {/* Thumbnail cover — shown until the player fires onReady.
            Eliminates the black screen while the iframe initialises. */}
        {!ytReady && thumbnailUrl && (
          <div className="absolute inset-0 z-20 pointer-events-none">
            <img
              src={thumbnailUrl}
              alt=""
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 flex items-center justify-center bg-black/30">
              <div className="w-16 h-16 rounded-full bg-black/60 flex items-center justify-center">
                <svg viewBox="0 0 24 24" fill="white" className="w-7 h-7 ml-1">
                  <path d="M8 5v14l11-7z" />
                </svg>
              </div>
            </div>
          </div>
        )}

        {ytEnded && (
          <div
            className="absolute inset-0 bg-black/90 flex flex-col items-center justify-center gap-4 z-30"
            onClick={(e) => e.stopPropagation()}
          >
            <p className="text-white/70 text-sm">Video complete</p>
            {onEnded && !autoPlayCancelled && (
              <p className="text-white/60 text-xs">
                Playing next lesson in {autoPlaySeconds}s
              </p>
            )}
            <button
              onClick={handleReplay}
              className="flex items-center gap-2 bg-white text-black font-semibold text-sm px-5 py-2.5 rounded-full hover:bg-white/90 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              Watch again
            </button>
            {onEnded && (
              <button
                onClick={() => setAutoPlayCancelled(true)}
                className="text-xs text-white/70 hover:text-white underline"
              >
                Cancel auto-play
              </button>
            )}
          </div>
        )}

        {/* Canvas watermark — CSS-proof, re-inserted by MutationObserver */}
        <WatermarkOverlay
          userName={user?.name ?? ""}
          userEmail={user?.email ?? ""}
          userPhone={user?.phone}
        />

        <div className="absolute bottom-2.5 left-2.5 z-40 flex items-center gap-1.5">
          <label className="sr-only" htmlFor={`video-speed-${lessonId}`}>Playback speed</label>
          <select
            id={`video-speed-${lessonId}`}
            aria-label="Playback speed"
            value={playbackRate}
            onChange={(event) => changePlaybackRate(Number(event.target.value))}
            className="h-7 rounded bg-black/70 px-1.5 text-xs text-white border border-white/20"
          >
            {[0.5, 0.75, 1, 1.25, 1.5, 1.75, 2].map((rate) => (
              <option key={rate} value={rate}>{rate}x</option>
            ))}
          </select>
          {availableQualities.length > 1 && (
            <>
              <label className="sr-only" htmlFor={`video-quality-${lessonId}`}>Video quality</label>
              <select
                id={`video-quality-${lessonId}`}
                aria-label="Video quality"
                value={quality}
                onChange={(event) => changeQuality(event.target.value)}
                className="h-7 max-w-24 rounded bg-black/70 px-1.5 text-xs text-white border border-white/20"
              >
                {availableQualities.map((level) => (
                  <option key={level} value={level}>{level === "default" ? "Auto" : level}</option>
                ))}
              </select>
            </>
          )}
          <button
            type="button"
            onClick={togglePictureInPicture}
            aria-label="Picture in picture"
            title={supportsWatermarkedPip ? "Picture in picture" : "Watermarked picture in picture is not supported by this browser"}
            disabled={!supportsWatermarkedPip}
            className="h-7 rounded bg-black/70 px-2 text-xs text-white border border-white/20 hover:bg-black/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            PiP
          </button>
        </div>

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
        onLoadedMetadata={(event) => {
          const video = event.currentTarget;
          video.playbackRate = playbackRate;
          const localPosition = readWatchPosition();
          const localResumePosition = getResumePosition(localPosition, 0, video.duration);
          if (localResumePosition !== null && isOutsideResumeTolerance(video.currentTime, localResumePosition)) {
            video.currentTime = localResumePosition;
          }
          if (lessonId) {
            api.getWatchPosition(lessonId).then(({ positionSeconds }) => {
              const resumePosition = getResumePosition(localPosition, positionSeconds, video.duration);
              if (resumePosition !== null && isOutsideResumeTolerance(video.currentTime, resumePosition)) {
                video.currentTime = resumePosition;
              }
            }).catch(() => {});
          }
        }}
        onTimeUpdate={(event) => saveWatchPosition(event.currentTarget.currentTime)}
        onPause={(event) => saveWatchPosition(event.currentTarget.currentTime)}
        onEnded={(event) => {
          saveWatchPosition(event.currentTarget.duration || event.currentTarget.currentTime);
          setYtEnded(true);
          setAutoPlayCancelled(false);
          setAutoPlaySeconds(10);
        }}
      />
      {ytEnded && (
        <div className="absolute inset-0 z-30 bg-black/90 flex flex-col items-center justify-center gap-3">
          <p className="text-white/70 text-sm">Video complete</p>
          {onEnded && !autoPlayCancelled && (
            <p className="text-white/60 text-xs">Playing next lesson in {autoPlaySeconds}s</p>
          )}
          {onEnded && (
            <button
              type="button"
              onClick={() => setAutoPlayCancelled(true)}
              className="text-xs text-white/70 hover:text-white underline"
            >
              Cancel auto-play
            </button>
          )}
          <button
            type="button"
            onClick={() => {
              setYtEnded(false);
              if (nativeVideoRef.current) {
                nativeVideoRef.current.currentTime = 0;
                nativeVideoRef.current.play();
              }
            }}
            className="flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-semibold text-black"
          >
            Watch again
          </button>
        </div>
      )}
      {/* Canvas watermark — survives CSS hiding & DOM removal */}
      <WatermarkOverlay
        userName={user?.name ?? ""}
        userEmail={user?.email ?? ""}
        userPhone={user?.phone}
      />
      {!ytEnded && (
        <div className="absolute bottom-12 left-2.5 z-40 flex items-center gap-1.5">
          <label className="sr-only" htmlFor={`native-video-speed-${lessonId}`}>Playback speed</label>
          <select
            id={`native-video-speed-${lessonId}`}
            aria-label="Playback speed"
            value={playbackRate}
            onChange={(event) => changePlaybackRate(Number(event.target.value))}
            className="h-7 rounded bg-black/70 px-1.5 text-xs text-white border border-white/20"
          >
            {[0.5, 0.75, 1, 1.25, 1.5, 1.75, 2].map((rate) => (
              <option key={rate} value={rate}>{rate}x</option>
            ))}
          </select>
          <button
            type="button"
            onClick={togglePictureInPicture}
            aria-label="Picture in picture"
            title={supportsWatermarkedPip ? "Picture in picture" : "Watermarked picture in picture is not supported by this browser"}
            disabled={!supportsWatermarkedPip}
            className="h-7 rounded bg-black/70 px-2 text-xs text-white border border-white/20 hover:bg-black/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            PiP
          </button>
        </div>
      )}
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
                  // Download button hidden for now
                  // <a
                  //   href={note.fileUrl}
                  //   download
                  //   className="flex items-center gap-1.5 text-xs text-primary hover:underline"
                  // >
                  //   <Download className="w-3.5 h-3.5" />
                  //   Download
                  // </a>
                  null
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
  // Edit state
  const [editingPostId, setEditingPostId] = useState<number | null>(null);
  const [editPostContent, setEditPostContent] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);
  const [editingReplyId, setEditingReplyId] = useState<number | null>(null);
  const [editReplyContent, setEditReplyContent] = useState("");
  const [savingReplyEdit, setSavingReplyEdit] = useState(false);
  // Delete confirmation state
  const [confirmDelete, setConfirmDelete] = useState<
    | { type: "post"; postId: number }
    | { type: "reply"; postId: number; replyId: number }
    | null
  >(null);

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

  const handleStartEditPost = (post: LessonPost) => {
    setEditingPostId(post.id);
    setEditPostContent(post.content);
    setReplyingTo(null);
  };

  const handleSaveEditPost = async (postId: number) => {
    if (!editPostContent.trim()) return;
    setSavingEdit(true);
    try {
      const { post } = await api.editPost(cohortSlug, lessonId, postId, editPostContent.trim());
      setPosts((prev) => prev.map((p) => (p.id === postId ? post : p)));
      setEditingPostId(null);
    } catch {
      // keep editing state open so user can retry
    } finally {
      setSavingEdit(false);
    }
  };

  const handleStartEditReply = (reply: LessonReply) => {
    setEditingReplyId(reply.id);
    setEditReplyContent(reply.content);
  };

  const handleSaveEditReply = async (postId: number, replyId: number) => {
    if (!editReplyContent.trim()) return;
    setSavingReplyEdit(true);
    try {
      const { reply } = await api.editReply(cohortSlug, lessonId, postId, replyId, editReplyContent.trim());
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? { ...p, replies: p.replies.map((r) => (r.id === replyId ? reply : r)) }
            : p
        )
      );
      setEditingReplyId(null);
    } catch {
      // keep editing state open so user can retry
    } finally {
      setSavingReplyEdit(false);
    }
  };

  const handleConfirmDelete = async () => {
  if (!confirmDelete) return;

  const deleteData = confirmDelete;

  // Close modal immediately
  setConfirmDelete(null);

  // Optimistic UI update
  if (deleteData.type === "post") {
    setPosts((prev) =>
      prev.filter(
        (p) => Number(p.id) !== Number(deleteData.postId)
      )
    );

    try {
      await api.deletePost(
        cohortSlug,
        lessonId,
        deleteData.postId
      );
    } catch (error) {
      console.error(error);
    }
  } else {
    setPosts((prev) =>
      prev.map((p) =>
        p.id === deleteData.postId
          ? {
              ...p,
              replies: p.replies.filter(
                (r) =>
                  Number(r.id) !== Number(deleteData.replyId)
              ),
              replyCount: p.replyCount - 1,
            }
          : p
      )
    );

    try {
      await api.deleteReply(
        cohortSlug,
        lessonId,
        deleteData.postId,
        deleteData.replyId
      );
    } catch (error) {
      console.error(error);
    }
  }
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
                          {editingPostId === post.id ? (
                            <div className="space-y-2 mt-1">
                              <textarea
                                autoFocus
                                value={editPostContent}
                                onChange={(e) => setEditPostContent(e.target.value)}
                                rows={3}
                                className="w-full text-sm bg-background border border-primary/50 rounded-md px-3 py-2 text-foreground resize-none focus:outline-none focus:ring-1 focus:ring-primary"
                                onKeyDown={(e) => {
                                  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleSaveEditPost(post.id);
                                  if (e.key === "Escape") setEditingPostId(null);
                                }}
                              />
                              <div className="flex gap-2 justify-end">
                                <button
                                  onClick={() => setEditingPostId(null)}
                                  className="text-xs text-muted hover:text-foreground px-2 py-1 rounded border border-border"
                                >
                                  Cancel
                                </button>
                                <button
                                  onClick={() => handleSaveEditPost(post.id)}
                                  disabled={!editPostContent.trim() || savingEdit}
                                  className="flex items-center gap-1 text-xs font-medium bg-primary text-white px-3 py-1 rounded disabled:opacity-50"
                                >
                                  {savingEdit ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                                  Save
                                </button>
                              </div>
                            </div>
                          ) : (
                            <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap break-words">{post.content}</p>
                          )}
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

                        {post.isEdited && editingPostId !== post.id && (
                          <span className="text-[10px] text-muted italic">edited</span>
                        )}
                        {post.isOwn && (
                          <>
                            {post.editCount < 2 && (
                              <button
                                onClick={() => handleStartEditPost(post)}
                                className="ml-auto flex items-center gap-1 text-xs text-muted hover:text-primary transition-colors"
                                title={`Edit post (${2 - post.editCount} edit${2 - post.editCount === 1 ? "" : "s"} remaining)`}
                              >
                                <PenLine className="w-3.5 h-3.5" />
                              </button>
                            )}
                            <button
                              onClick={() => setConfirmDelete({ type: "post", postId: post.id })}
                              className={`${post.editCount >= 2 ? "ml-auto " : ""}flex items-center gap-1 text-xs text-muted hover:text-red-500 transition-colors`}
                              title="Delete post"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </>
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
                                  {reply.isEdited && editingReplyId !== reply.id && (
                                    <span className="text-[10px] text-muted italic">edited</span>
                                  )}
                                  {reply.isOwn && (
                                    <div className="ml-auto flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-all">
                                      {reply.editCount < 2 && (
                                        <button
                                          onClick={() => handleStartEditReply(reply)}
                                          className="text-muted hover:text-primary transition-colors"
                                          title={`Edit reply (${2 - reply.editCount} edit${2 - reply.editCount === 1 ? "" : "s"} remaining)`}
                                        >
                                          <PenLine className="w-3 h-3" />
                                        </button>
                                      )}
                                      <button
                                        onClick={() => setConfirmDelete({ type: "reply", postId: post.id, replyId: reply.id })}
                                        className="text-muted hover:text-red-500 transition-colors"
                                        title="Delete reply"
                                      >
                                        <Trash2 className="w-3 h-3" />
                                      </button>
                                    </div>
                                  )}
                                </div>
                                {editingReplyId === reply.id ? (
                                  <div className="space-y-2 mt-1">
                                    <textarea
                                      autoFocus
                                      value={editReplyContent}
                                      onChange={(e) => setEditReplyContent(e.target.value)}
                                      rows={2}
                                      className="w-full text-sm bg-background border border-primary/50 rounded-md px-3 py-2 text-foreground resize-none focus:outline-none focus:ring-1 focus:ring-primary"
                                      onKeyDown={(e) => {
                                        if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleSaveEditReply(post.id, reply.id);
                                        if (e.key === "Escape") setEditingReplyId(null);
                                      }}
                                    />
                                    <div className="flex gap-2 justify-end">
                                      <button
                                        onClick={() => setEditingReplyId(null)}
                                        className="text-xs text-muted hover:text-foreground px-2 py-1 rounded border border-border"
                                      >
                                        Cancel
                                      </button>
                                      <button
                                        onClick={() => handleSaveEditReply(post.id, reply.id)}
                                        disabled={!editReplyContent.trim() || savingReplyEdit}
                                        className="flex items-center gap-1 text-xs font-medium bg-primary text-white px-3 py-1 rounded disabled:opacity-50"
                                      >
                                        {savingReplyEdit ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                                        Save
                                      </button>
                                    </div>
                                  </div>
                                ) : (
                                  <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap break-words">{reply.content}</p>
                                )}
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

      {/* Delete Confirmation Modal */}
      {confirmDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
          <div className="bg-surface-1 border border-border rounded-xl p-6 max-w-sm w-full mx-4 shadow-xl">
            <h3 className="text-base font-semibold text-foreground mb-2">
              Delete {confirmDelete.type === "post" ? "Post" : "Reply"}?
            </h3>
            <p className="text-sm text-muted mb-6">
              This action cannot be undone.
              {confirmDelete.type === "post" &&
                " All replies to this post will also be deleted."}
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setConfirmDelete(null)}
                className="text-sm text-muted hover:text-foreground px-4 py-2 rounded-lg border border-border transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmDelete}
                className="text-sm font-medium bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
/**
 * AIQuizSection Component
 * -----------------------
 * Interactive, stepped AI Knowledge Check component embedded inside the lesson curriculum view.
 * 
 * Key Architecture Highlights:
 * 1. Stepped Card Navigation: Renders one question at a time with smooth framer-motion transitions.
 * 2. Deduplication & Persistence: Re-uses cached questions for the user/lesson if available.
 * 3. Secure Backend Evaluation: Correct answers & explanations are hidden until student submits.
 * 4. Auto-advance & Navigation Controls: Smoothly advances on answer selection while allowing 
 *    free previous/next navigation and question dot jumping.
 */
function AIQuizSection({ 
  lessonId, 
  generatedQuiz, 
  quizAttempt 
}: { 
  lessonId: number; 
  generatedQuiz?: GeneratedQuizQuestion[]; 
  quizAttempt?: GeneratedQuizAttempt | null;
}) {
  // --- Component State ---
  const [questions, setQuestions] = useState<GeneratedQuizQuestion[]>(generatedQuiz || []);
  const [attempt, setAttempt] = useState<GeneratedQuizAttempt | null>(quizAttempt || null);
  const [currentIndex, setCurrentIndex] = useState(0); // Current active question in stepped card view
  const [loading, setLoading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [answers, setAnswers] = useState<Record<number, number>>({}); // Map of question_id -> selected_index
  const [results, setResults] = useState<QuizEvaluationResult | null>(null); // Score and explanations after submission
  const [error, setError] = useState<string | null>(null);

  // Triggers backend AI generation (or fetches existing deduplicated quiz)
  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.generateQuiz(lessonId);
      setQuestions(res.questions);
      setAttempt(null);
      setResults(null);
      setAnswers({});
      setCurrentIndex(0);
    } catch (err: any) {
      console.error(err);
      setError(err?.data?.error || "Unable to generate quiz. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  // Submits user's selected answers for backend evaluation
  const handleSubmit = async () => {
    setEvaluating(true);
    try {
      const answersList = Object.entries(answers).map(([qId, sIdx]) => ({
        question_id: parseInt(qId),
        selected_index: sIdx
      }));
      const res = await api.evaluateQuiz(lessonId, answersList);
      setResults(res);
      setAttempt({ id: 0, score: res.score, totalQuestions: res.total_questions, attemptedAt: new Date().toISOString() });
      setCurrentIndex(0);
    } catch (err) {
      console.error(err);
    } finally {
      setEvaluating(false);
    }
  };

  // Resets local attempt state to allow retaking the quiz
  const resetQuiz = () => {
    setAttempt(null);
    setResults(null);
    setAnswers({});
    setCurrentIndex(0);
  };

  if (questions.length === 0 && !loading) {
    return (
      <div className="flex flex-col items-center py-8 px-6 w-full text-center bg-surface-2 rounded-2xl border border-border/80 shadow-xs">
        <div className="w-16 h-16 rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center mb-4">
          <Brain className="w-8 h-8 text-primary" />
        </div>
        <h3 className="text-xl font-bold text-foreground mb-2">AI Quiz Generator</h3>
        <p className="text-muted-foreground text-sm max-w-md mb-6">
          Generate a custom quiz based on this lesson's transcript and notes to test your understanding step by step.
        </p>
        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-500 text-sm max-w-md">
            {error}
          </div>
        )}
        <Button onClick={handleGenerate} variant="primary" className="px-6 py-2.5 shadow-md hover:shadow-primary/20">
          <Sparkles className="w-4 h-4 mr-2" /> Generate Quiz
        </Button>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center py-12 w-full text-center bg-surface-2 rounded-2xl border border-border">
        <Loader2 className="w-8 h-8 text-primary animate-spin mb-4" />
        <h3 className="text-lg font-semibold text-foreground">Analyzing lecture content...</h3>
        <p className="text-muted-foreground text-sm mt-1">Generating your personalized stepped quiz</p>
      </div>
    );
  }

  if (attempt && !results) {
    return (
      <div className="flex flex-col items-center py-8 px-6 w-full text-center bg-surface-2 rounded-2xl border border-border shadow-xs">
        <div className="w-16 h-16 rounded-full bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center mb-4">
          <CheckCircle className="w-8 h-8 text-emerald-500" />
        </div>
        <h3 className="text-2xl font-bold text-foreground mb-2">Quiz Attempt Recorded</h3>
        <p className="text-muted-foreground mb-6">
          You previously scored <strong className="text-primary font-bold">{attempt.score} / {attempt.totalQuestions}</strong> on this quiz.
        </p>
        <Button onClick={resetQuiz} variant="secondary" className="px-6">
          Retake Quiz
        </Button>
      </div>
    );
  }

  const currentQ = questions[currentIndex];
  const answeredCount = Object.keys(answers).length;
  const currentResult = results?.results.find((r) => r.question_id === currentQ?.id);

  return (
    <div className="w-full py-6 bg-surface-2/40 border border-border/60 rounded-3xl p-6 md:p-8 shadow-xs">
      {/* Header with Title & Live Stats */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-6 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-primary/10 rounded-xl border border-primary/20">
            <Brain className="w-6 h-6 text-primary" />
          </div>
          <div>
            <h3 className="text-xl font-bold text-foreground">AI Knowledge Check</h3>
            <p className="text-xs text-muted-foreground">Lesson Assessment</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {!results ? (
            <div className="flex items-center gap-2 bg-background border border-border px-3.5 py-1.5 rounded-full text-xs font-medium text-foreground">
              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              <span>Answered: <strong className="text-primary">{answeredCount}</strong> / {questions.length}</span>
            </div>
          ) : (
            <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 px-4 py-1.5 rounded-full text-emerald-500 font-bold text-sm">
              <CheckCircle className="w-4 h-4" />
              <span>Score: {results.score} / {results.total_questions} ({results.percentage}%)</span>
            </div>
          )}
        </div>
      </div>

      {/* Progress Bar */}
      <div className="w-full bg-background/80 rounded-full h-2 mb-6 overflow-hidden border border-border/40">
        <div 
          className="bg-primary h-full transition-all duration-300 ease-out rounded-full"
          style={{ width: `${((currentIndex + 1) / questions.length) * 100}%` }}
        />
      </div>

      {/* Question Card */}
      {currentQ && (
        <AnimatePresence mode="wait">
          <motion.div 
            key={currentQ.id}
            initial={{ opacity: 0, x: 15 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -15 }}
            transition={{ duration: 0.2 }}
            className="bg-background rounded-2xl p-6 md:p-8 border border-border"
          >
            {/* Question Card Header */}
            <div className="flex items-center justify-between gap-4 mb-4">
              <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground px-2.5 py-1 rounded-md bg-surface-2 border border-border/40">
                Question {currentIndex + 1} of {questions.length}
              </span>
              <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-primary/10 text-primary border border-primary/20 capitalize">
                {currentQ.questionType === "true_false" ? "True / False" : "Multiple Choice"}
              </span>
            </div>

            <h4 className="text-lg md:text-xl font-semibold text-foreground leading-relaxed mb-6">
              {currentQ.question}
            </h4>

            {/* Options List */}
            <div className="space-y-3 mb-6">
              {currentQ.options.map((opt, optIdx) => {
                const isSelected = answers[currentQ.id] === optIdx;
                const optionLetters = ["A", "B", "C", "D"];
                
                let borderClass = isSelected 
                  ? "border-primary bg-primary/10 ring-1 ring-primary/30" 
                  : "border-border/80 hover:border-primary/50 hover:bg-surface-2/60 bg-background";
                let icon = null;

                if (results && currentResult) {
                  const isCorrectOption = currentResult.correct_answer === optIdx;
                  const isSelectedOption = currentResult.selected_index === optIdx;

                  if (isCorrectOption) {
                    borderClass = "border-emerald-500 bg-emerald-500/10 text-emerald-600 font-medium";
                    icon = <CheckCircle className="w-5 h-5 text-emerald-500 shrink-0" />;
                  } else if (isSelectedOption) {
                    borderClass = "border-red-500 bg-red-500/10 text-red-600";
                    icon = <XCircle className="w-5 h-5 text-red-500 shrink-0" />;
                  } else {
                    borderClass = "border-border/40 bg-background/40 opacity-40";
                  }
                }

                return (
                  <button
                    key={optIdx}
                    disabled={!!results}
                    onClick={() => {
                      setAnswers(prev => ({ ...prev, [currentQ.id]: optIdx }));
                      if (!results && currentIndex < questions.length - 1) {
                        setTimeout(() => {
                          setCurrentIndex(prev => Math.min(questions.length - 1, prev + 1));
                        }, 250);
                      }
                    }}
                    className={`w-full flex items-center justify-between p-4 rounded-xl border transition-all text-left group cursor-pointer ${borderClass}`}
                  >
                    <div className="flex items-center gap-3">
                      <span className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold border shrink-0 transition-colors ${
                        isSelected 
                          ? "bg-primary text-white border-primary" 
                          : "bg-surface-2 border-border text-muted-foreground group-hover:border-primary/40 group-hover:text-foreground"
                      }`}>
                        {currentQ.questionType === "true_false" ? (optIdx === 0 ? "T" : "F") : optionLetters[optIdx] || optIdx + 1}
                      </span>
                      <span className="text-sm md:text-base text-foreground font-medium">{opt}</span>
                    </div>
                    {icon}
                  </button>
                );
              })}
            </div>

            {/* Explanation box after evaluation */}
            {currentResult && (
              <div className={`p-4 rounded-xl border text-sm ${
                currentResult.is_correct 
                  ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-700 dark:text-emerald-300" 
                  : "bg-red-500/10 border-red-500/20 text-red-700 dark:text-red-300"
              }`}>
                <p className="font-semibold mb-1 flex items-center gap-1.5">
                  {currentResult.is_correct ? <CheckCircle className="w-4 h-4 text-emerald-500 inline" /> : <XCircle className="w-4 h-4 text-red-500 inline" />}
                  {currentResult.is_correct ? "Correct!" : "Incorrect"}
                </p>
                <p className="text-foreground/90 leading-relaxed"><strong className="text-foreground">Explanation:</strong> {currentResult.explanation}</p>
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      )}

      {/* Footer Navigation Bar */}
      <div className="mt-6 flex items-center justify-between gap-4 pt-4 border-t border-border/60">
        <Button
          variant="secondary"
          size="sm"
          disabled={currentIndex === 0}
          onClick={() => setCurrentIndex(prev => Math.max(0, prev - 1))}
          className="px-4"
        >
          <ChevronLeft className="w-4 h-4 mr-1" /> Previous
        </Button>

        <div className="flex items-center gap-2">
          {questions.map((_, qIdx) => {
            const isQAnswered = answers[questions[qIdx].id] !== undefined;
            const isCurrent = qIdx === currentIndex;
            return (
              <button
                key={qIdx}
                onClick={() => setCurrentIndex(qIdx)}
                className={`w-2.5 h-2.5 rounded-full transition-all cursor-pointer ${
                  isCurrent 
                    ? "w-6 bg-primary" 
                    : isQAnswered 
                    ? "bg-primary/40" 
                    : "bg-border hover:bg-muted-foreground/30"
                }`}
                title={`Question ${qIdx + 1}`}
              />
            );
          })}
        </div>

        {currentIndex < questions.length - 1 ? (
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setCurrentIndex(prev => Math.min(questions.length - 1, prev + 1))}
            className="px-4"
          >
            Next <ChevronRight className="w-4 h-4 ml-1" />
          </Button>
        ) : !results ? (
          <Button
            variant="primary"
            size="sm"
            disabled={evaluating || answeredCount < questions.length}
            onClick={handleSubmit}
            className="px-5 shadow-xs"
          >
            {evaluating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Sparkles className="w-4 h-4 mr-2" />}
            Submit Quiz
          </Button>
        ) : (
          <Button
            variant="secondary"
            size="sm"
            onClick={resetQuiz}
            className="px-4"
          >
            Retake Quiz
          </Button>
        )}
      </div>
    </div>
  );
}

function FlashcardsViewer({ lesson }: { lesson: CurriculumLesson }) {
  const [flashcards, setFlashcards] = useState<Flashcard[]>(lesson.flashcards || []);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setIsGenerating(true);
    setError(null);
    try {
      const res = await api.generateFlashcards(lesson.id);
      setFlashcards(res.flashcards);
      setCurrentIndex(0);
      setIsFlipped(false);
    } catch (err: any) {
      setError(err.message || "Failed to generate flashcards");
    } finally {
      setIsGenerating(false);
    }
  };

  if (flashcards.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 px-4 bg-surface-1 rounded-xl border border-border">
        <h3 className="text-lg font-semibold text-foreground mb-2 flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-primary" /> AI Flashcards
        </h3>
        <p className="text-sm text-muted mb-6 text-center max-w-md">
          Generate interactive flashcards from this lesson's content to test your knowledge and reinforce key concepts.
        </p>
        {error && <p className="text-red-500 text-sm mb-4">{error}</p>}
        <Button onClick={handleGenerate} disabled={isGenerating} variant="primary" className="glow-primary">
          {isGenerating ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" /> Generating...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4 mr-2" /> Generate Flashcards
            </>
          )}
        </Button>
      </div>
    );
  }

  const currentCard = flashcards[currentIndex];

  return (
    <div className="flex flex-col items-center py-6">
      <h3 className="text-lg font-semibold text-foreground mb-6 w-full flex items-center gap-2">
        <Sparkles className="w-5 h-5 text-primary" /> Flashcards ({currentIndex + 1}/{flashcards.length})
      </h3>
      
      {/* 3D Flip Card */}
      <div 
        className="relative w-full max-w-2xl aspect-[3/2] cursor-pointer"
        style={{ perspective: "1000px" }}
        onClick={() => setIsFlipped(!isFlipped)}
      >
        <motion.div
          className="w-full h-full relative"
          style={{ transformStyle: "preserve-3d" }}
          animate={{ rotateX: isFlipped ? 180 : 0 }}
          transition={{ type: "spring", stiffness: 260, damping: 20 }}
        >
          {/* Front */}
          <div 
            className="absolute inset-0 flex flex-col items-center justify-center p-8 rounded-2xl bg-gradient-to-br from-surface-1 to-background border border-primary/20 shadow-2xl shadow-black/40 hover:border-primary/40 transition-all duration-300 group"
            style={{ backfaceVisibility: "hidden" }}
          >
            <span className="absolute top-6 left-6 text-xs font-bold text-primary/80 uppercase tracking-widest flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary/80 animate-pulse"></span> Concept
            </span>
            <p className="text-2xl md:text-3xl text-foreground text-center font-bold tracking-tight leading-relaxed px-4">
              {currentCard.front}
            </p>
            <span className="absolute bottom-6 text-xs text-muted-foreground font-medium flex items-center gap-1 group-hover:text-primary/70 transition-colors duration-300">
              Click to reveal <ChevronRight className="w-3 h-3" />
            </span>
          </div>

          {/* Back */}
          <div 
            className="absolute inset-0 flex flex-col items-center p-8 pt-16 pb-12 rounded-2xl bg-gradient-to-tl from-primary/10 via-background to-background border border-primary/30 shadow-2xl shadow-primary/10 overflow-y-auto hover:border-primary/50 transition-colors duration-300 group" 
            style={{ backfaceVisibility: "hidden", transform: "rotateX(180deg)" }}
          >
            <span className="absolute top-6 left-6 text-xs font-bold text-primary uppercase tracking-widest flex items-center gap-2">
              <Sparkles className="w-3 h-3" /> Explanation
            </span>
            <div className="w-full flex-1 flex flex-col justify-center text-lg md:text-xl text-foreground/90 text-left leading-relaxed">
              <ul className="space-y-4">
                {currentCard.back.replace(/([.!?])\s*(-\s)/g, "$1\n$2").split('\n').map((line, i) => {
                  const trimmed = line.trim();
                  if (!trimmed) return null;
                  if (trimmed.startsWith('-')) {
                    return <li key={i} className="ml-6 list-disc pl-2 marker:text-primary/70">{trimmed.substring(1).trim()}</li>;
                  }
                  return <p key={i} className={i > 0 ? "mt-5" : ""}>{trimmed}</p>;
                })}
              </ul>
            </div>
            <span className="absolute bottom-6 text-xs text-muted-foreground font-medium group-hover:text-primary/70 transition-colors duration-300">
              Click to flip back
            </span>
          </div>
        </motion.div>
      </div>

      {/* Navigation */}
      <div className="flex items-center gap-4 mt-8">
        <Button 
          variant="secondary" 
          onClick={() => { setIsFlipped(false); setCurrentIndex(Math.max(0, currentIndex - 1)); }}
          disabled={currentIndex === 0}
        >
          <ChevronLeft className="w-4 h-4 mr-1" /> Previous
        </Button>
        <Button 
          variant="secondary" 
          onClick={() => { setIsFlipped(false); setCurrentIndex(Math.min(flashcards.length - 1, currentIndex + 1)); }}
          disabled={currentIndex === flashcards.length - 1}
        >
          Next <ChevronRight className="w-4 h-4 ml-1" />
        </Button>
      </div>
    </div>
  );
}

function LessonContent({
  lesson,
  cohortSlug,
  onLessonComplete,
  isBookmarked,
  onToggleBookmark,
  onVideoEnded,
  focusMode = false,
}: {
  lesson: CurriculumLesson;
  cohortSlug: string;
  onLessonComplete?: () => void;
  isBookmarked?: boolean;
  onToggleBookmark?: (lessonId: number, e: React.MouseEvent) => void;
  onVideoEnded?: () => void;
  focusMode?: boolean;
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
      {/* Lesson title + Add Note button — hidden in focus mode so only the video remains */}
      <AnimatePresence initial={false}>
        {!focusMode && (
          <motion.div
            key="lesson-header"
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="flex items-start justify-between gap-4"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold text-foreground leading-tight">
                  {lesson.title}
                </h1>
                <button
                  onClick={(e) => onToggleBookmark?.(lesson.id, e)}
                  disabled={!onToggleBookmark}
                  title={isBookmarked ? "Remove bookmark" : "Bookmark lesson"}
                  className={`
                    flex items-center justify-center p-1.5 rounded-full transition-all shrink-0
                    ${
                      isBookmarked
                        ? "text-primary bg-primary/10 hover:bg-primary/20"
                        : "text-muted hover:text-foreground hover:bg-surface-2"
                    }
                    ${!onToggleBookmark ? "opacity-50 cursor-not-allowed" : ""}
                  `}
                  aria-label={isBookmarked ? "Remove bookmark" : "Bookmark lesson"}
                >
                  <Bookmark className={`w-5 h-5 transition-transform ${isBookmarked ? "fill-current scale-110" : "scale-100"}`} />
                </button>
              </div>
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
          </motion.div>
        )}
      </AnimatePresence>

      {showVideo && lesson.video && (
        <div className="space-y-3">
          {/* Video at full width */}
          <VideoPlayer
            ref={playerRef}
            videoUrl={lesson.video.videoUrl}
            thumbnailUrl={lesson.video.thumbnailUrl}
            cohortSlug={cohortSlug}
            lessonId={lesson.id}
            currentDuration={lesson.estimatedDurationSeconds}
            onEnded={onVideoEnded}
          />

          {/* Meta row, inline note form, and notes panel — fade out together as one group */}
          <AnimatePresence initial={false}>
            {!focusMode && (
              <motion.div
                key="video-extras"
                exit={{ opacity: 0 }}
                transition={{ duration: 0.25 }}
                className="space-y-3"
              >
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
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      )}

      {/* Study notes, embeds, practice questions, and discussion thread — fade out together as one group */}
      <AnimatePresence initial={false}>
        {!focusMode && (
          <motion.div
            key="lesson-supporting-content"
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="space-y-8"
          >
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
              <AIQuizSection
                lessonId={lesson.id}
                generatedQuiz={lesson.generatedQuiz}
                quizAttempt={lesson.quizAttempt}
              />
            </div>

            <div className="border-t border-border pt-8">
              <FlashcardsViewer lesson={lesson} />
            </div>

            <div className="border-t border-border pt-8">
              <LectureThread lessonId={lesson.id} cohortSlug={cohortSlug} />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ─── Focus Preparation Overlay ─────────────────────────────────────────────
const FOCUS_PREP_CARDS = [
  { icon: Compass, title: "Navigation", status: "Hidden" },
  { icon: PanelLeft, title: "Sidebar", status: "Hidden" },
  { icon: StickyNote, title: "Notes & Discussions", status: "Hidden" },
  { icon: Maximize, title: "Video Player", status: "Expanded" },
];

function FocusPrepOverlay({
  isOpen,
  onCancel,
  onStart,
}: {
  isOpen: boolean;
  onCancel: () => void;
  onStart: () => void;
}) {
  useEffect(() => {
    if (!isOpen) return;
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    document.addEventListener("keydown", handleEscape);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", handleEscape);
      document.body.style.overflow = "";
    };
  }, [isOpen, onCancel]);

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.25 }}
          className="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-black/70 backdrop-blur-md"
          onClick={onCancel}
        >
          <div
            className="relative w-full max-w-xl flex flex-col items-center text-center"
            onClick={(e) => e.stopPropagation()}
          >
            <span className="text-5xl mb-4" role="img" aria-label="Brain">
              🧠
            </span>
            <h2 className="text-2xl font-semibold text-white">
              Start Focus Session
            </h2>
            <p className="mt-2 text-sm text-white/60 max-w-sm">
              Everything except your lesson will step aside, so you can focus
              without distractions.
            </p>

            <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 gap-3 w-full">
              {FOCUS_PREP_CARDS.map(({ icon: Icon, title, status }) => (
                <div
                  key={title}
                  className="flex items-center gap-3 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm p-4 text-left transition-all duration-200 hover:border-primary/50 hover:-translate-y-1 hover:shadow-lg hover:shadow-primary/20"
                >
                  <div className="w-9 h-9 rounded-lg bg-white/10 flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4 text-white" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-white">{title}</p>
                    <p className="text-xs text-white/50">{status}</p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-8 flex w-full gap-3">
              <Button variant="secondary" className="flex-1" onClick={onCancel}>
                Cancel
              </Button>
              <Button variant="primary" className="flex-1" onClick={onStart}>
                <Sparkles className="w-4 h-4" />
                Start Focus Session →
              </Button>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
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
  const { addRecentLesson } = useRecentLessons();

  useEffect(() => {
    if (currentLesson && curriculum && slug) {
      // Find the module containing this lesson to get its ID
      let moduleId = 0;
      for (const mod of curriculum.modules) {
        if (mod.lessons.some(l => l.id === currentLesson.id)) {
          moduleId = mod.id;
          break;
        }
      }

      addRecentLesson({
        lessonId: currentLesson.id,
        lessonTitle: currentLesson.title,
        lessonUrl: `/cohort/${slug}/curriculum?lesson=${currentLesson.id}`,
        cohortSlug: slug,
        cohortName: curriculum.cohort?.name || "Course",
        type: "video" in currentLesson ? "video" : "notes" in currentLesson ? "notes" : "mcqs" in currentLesson ? "mcq" : "unknown",
        moduleId,
      });
    }
  }, [currentLesson?.id]);


  const { isBlackedOut } = useScreenProtection({
    user,
    lessonId: currentLesson?.id ?? null,
    cohortSlug: slug,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [lessonLoading, setLessonLoading] = useState(false);
  const [pendingLessonId, setPendingLessonId] = useState<number | null>(null);
  const lessonRequestRef = useRef(0);
  const mainRef = useRef<HTMLElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [bookmarkedLessonIds, setBookmarkedLessonIds] = useState<Set<number>>(new Set());
  // Initialized from the URL so the Hub page can deep-link straight into the
  // roadmap (?view=roadmap) — not kept in sync afterward, tab clicks are just
  // local state so they don't fight with the `lesson` search param.
  const [activeView, setActiveView] = useState<"lesson" | "roadmap">(() =>
    searchParams.get("view") === "roadmap" ? "roadmap" : "lesson",
  );
  const [focusMode, setFocusMode] = useState(false);
  const [showFocusModePrompt, setShowFocusModePrompt] = useState(false);

  const toggleFocusMode = () => {
    setFocusMode((prev) => {
      const next = !prev;
      if (next) setMobileSidebarOpen(false);
      return next;
    });
  };

  const enterFocusMode = () => {
    setShowFocusModePrompt(false);
    setMobileSidebarOpen(false);
    setFocusMode(true);
  };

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
    // Kick off YouTube API load immediately — runs in parallel with the
    // curriculum fetch so the player is ready before the user clicks a lesson.
    loadYouTubeAPI();
    const load = async () => {
      try {
        const [data, bookmarksRes] = await Promise.all([
          api.getCurriculum(slug),
          api.getBookmarks().catch(() => ({ bookmarks: [] }))
        ]);
        setBookmarkedLessonIds(new Set(bookmarksRes.bookmarks.map(b => b.lessonId)));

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

  const findNextLesson = (
    modules: CurriculumModule[],
    lessonId: number,
  ): CurriculumLesson | undefined => {
    const lessons = modules.flatMap((module) => module.lessons);
    const index = lessons.findIndex((lesson) => lesson.id === lessonId);
    if (index < 0) return undefined;
    return lessons.slice(index + 1).find((lesson) =>
      lesson.isFreePreview ||
      Boolean(lesson.video || lesson.notes || lesson.mcqs)
    );
  };

  const loadLesson = useCallback(
    async (
      cohortSlug: string,
      lessonId: number,
      curriculumData?: CurriculumResponse,
    ) => {
      const requestId = ++lessonRequestRef.current;
      setLessonLoading(true);
      setPendingLessonId(lessonId);
      try {
        const data = await api.getLesson(cohortSlug, lessonId);
        if (requestId !== lessonRequestRef.current) return;
        setCurrentLesson(data.lesson);
        track(AnalyticsEvent.LESSON_VIEWED, { lesson_id: lessonId, cohort_slug: cohortSlug, lesson_title: data.lesson.title, lesson_type: data.lesson.lessonType, is_free_preview: data.lesson.isFreePreview });
        setSearchParams({ lesson: String(lessonId) }, { replace: true });
      } catch {
        if (requestId !== lessonRequestRef.current) return;
        // Fall back to the lesson metadata we already have
        const meta = findLesson(
          (curriculumData ?? curriculum)?.modules ?? [],
          lessonId,
        );
        if (meta) setCurrentLesson(meta);
      } finally {
        if (requestId === lessonRequestRef.current) {
          setLessonLoading(false);
          setPendingLessonId(null);
          setIsLoading(false);
        }
      }
    },
    [curriculum, setSearchParams],
  );
  useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 });
  }, [currentLesson?.id]);

  const handleSelectLesson = (lessonId: number) => {
    if (!slug) return;
    loadLesson(slug, lessonId);
    setActiveView("lesson");
  };

  const handleToggleBookmark = async (lessonId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    // Optimistic update
    setBookmarkedLessonIds((prev) => {
      const next = new Set(prev);
      if (next.has(lessonId)) next.delete(lessonId);
      else next.add(lessonId);
      return next;
    });
    try {
      await api.toggleBookmark(lessonId);
    } catch (err) {
      console.error(err);
      // Rollback
      setBookmarkedLessonIds((prev) => {
        const next = new Set(prev);
        if (next.has(lessonId)) next.delete(lessonId);
        else next.add(lessonId);
        return next;
      });
    }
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
    setCurrentLesson((prev) => {
      if (prev && prev.id === lessonId) {
        return { ...prev, completed };
      }
      return prev;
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
      setCurrentLesson((prev) => {
        if (prev && prev.id === lessonId) {
          return { ...prev, completed: !completed };
        }
        return prev;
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

  // Course/Roadmap/Focus are local activeView/Focus Mode controls, not navigation — hidden from CohortPageNav's own list and rendered via pageControls instead.
  const { base: viewTabBase, active: viewTabActive, inactive: viewTabInactive } = COHORT_TAB_CLASS;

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

      {/* ── Top Navigation — fades out while Focus Mode is on ── */}
      <AnimatePresence initial={false}>
        {!focusMode && (
          <motion.div key="topnav" exit={{ opacity: 0 }} transition={{ duration: 0.28 }}>
            <CohortPageNav
              slug={curriculum.cohort.slug}
              cohortName={curriculum.cohort.name}
              activeTab={activeView === "roadmap" ? "roadmap" : "curriculum"}
              hideNavItems={["curriculum", "roadmap"]}
              menuToggle={
                <button
                  onClick={() => setMobileSidebarOpen(true)}
                  className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
                  aria-label="Toggle sidebar"
                >
                  <Menu className="w-5 h-5" />
                </button>
              }
              pageControls={
                <>
                  <button
                    type="button"
                    onClick={() => setActiveView("lesson")}
                    className={`${viewTabBase} ${activeView === "lesson" ? viewTabActive : viewTabInactive}`}
                  >
                    <GraduationCap className="w-4 h-4 shrink-0" />
                    <span className="hidden sm:inline">Course</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveView("roadmap")}
                    className={`${viewTabBase} ${activeView === "roadmap" ? viewTabActive : viewTabInactive}`}
                  >
                    <MapIcon className="w-4 h-4 shrink-0" />
                    <span className="hidden sm:inline">Roadmap</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowFocusModePrompt(true)}
                    aria-label="Focus Mode"
                    title="Focus Mode"
                    className={`${viewTabBase} ${viewTabInactive}`}
                  >
                    <Lightbulb className="w-4 h-4 shrink-0" />
                    <span className="hidden sm:inline">Focus</span>
                  </button>
                </>
              }
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Focus Preparation Overlay — confirms intent before entering; VideoPlayer lives outside this tree and is never touched */}
      <FocusPrepOverlay
        isOpen={showFocusModePrompt}
        onCancel={() => setShowFocusModePrompt(false)}
        onStart={enterFocusMode}
      />

      {/* Floating exit button — the only way back once the navbar is hidden */}
      {focusMode && (
        <button
          onClick={toggleFocusMode}
          aria-label="Exit focus mode"
          title="Exit focus mode"
          className="fixed top-4 right-4 z-40 flex items-center justify-center w-11 h-11 rounded-full bg-primary text-white glow-primary hover:bg-primary/90 transition-colors focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-background"
        >
          <Lightbulb className="w-5 h-5" />
        </button>
      )}

      {/* Mobile Sidebar Overlay — hidden in Roadmap view */}
      {mobileSidebarOpen && activeView !== "roadmap" && (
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
                currentLessonId={pendingLessonId ?? currentLesson?.id ?? null}
                onSelectLesson={handleSelectLesson}
                onCompleteLesson={handleCompleteLesson}
                bookmarkedLessonIds={bookmarkedLessonIds}
                onToggleBookmark={handleToggleBookmark}
              />
            </div>
          </div>
        </div>
      )}

      {/* Main Layout */}
      <motion.div layout transition={{ duration: 0.28, ease: "easeInOut" }} className="flex flex-1 overflow-hidden">
        {/* Desktop Sidebar — hidden in Roadmap view, slides away while Focus Mode is on */}
        <AnimatePresence initial={false}>
          {!focusMode && activeView !== "roadmap" && (
            <motion.aside
              key="sidebar"
              exit={{ opacity: 0, x: -40 }}
              transition={{ duration: 0.28 }}
              className="w-72 shrink-0 hidden lg:block overflow-hidden"
            >
              <Sidebar
                modules={curriculum.modules}
                currentLessonId={pendingLessonId ?? currentLesson?.id ?? null}
                onSelectLesson={handleSelectLesson}
                onCompleteLesson={handleCompleteLesson}
                bookmarkedLessonIds={bookmarkedLessonIds}
                onToggleBookmark={handleToggleBookmark}
              />
            </motion.aside>
          )}
        </AnimatePresence>

        {/* Content */}
        <motion.main ref={mainRef} layout transition={{ duration: 0.28, ease: "easeInOut" }} className="flex-1 overflow-y-auto">
          {activeView === "roadmap" ? (
            <div className="px-4 sm:px-6 py-6 sm:py-8">
              <RoadmapView
                curriculum={curriculum}
                onSelectLesson={handleSelectLesson}
                onBackToLesson={() => setActiveView("lesson")}
              />
            </div>
          ) : (
            <motion.div
              layout
              transition={{ duration: 0.28, ease: "easeInOut" }}
              className={
                focusMode
                  ? "max-w-6xl mx-auto px-4 sm:px-6 py-6 sm:py-10 h-full flex flex-col justify-center"
                  : "max-w-4xl mx-auto px-4 sm:px-6 py-6 sm:py-8"
              }
            >
              {currentLesson ? (
                <div
                  aria-busy={lessonLoading}
                  className={`transition-opacity duration-200 ${
                    lessonLoading ? "opacity-60 pointer-events-none" : "opacity-100"
                  }`}
                >
                  <LessonContent
                    key={currentLesson.id}
                    lesson={currentLesson}
                    cohortSlug={slug!}
                    onLessonComplete={() => {}}
                    isBookmarked={bookmarkedLessonIds.has(currentLesson.id)}
                    onToggleBookmark={handleToggleBookmark}
                    onVideoEnded={() => {
                      const nextLesson = findNextLesson(curriculum.modules, currentLesson.id);
                      if (nextLesson) handleSelectLesson(nextLesson.id);
                    }}
                    focusMode={focusMode}
                  />
                </div>
              ) : lessonLoading ? (
                <div className="flex items-center justify-center py-24">
                  <Loader2 className="w-6 h-6 animate-spin text-primary" />
                </div>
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
            </motion.div>
          )}
        </motion.main>
      </motion.div>
    </div>
  );
}
