// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect } from "react";
import { Link, useParams, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type VideoNote } from "~/lib/api";
import { ArrowLeft, BookOpen, Loader2, StickyNote, Trash2 } from "lucide-react";
import { CohortPageNav } from "~/components/CohortPageNav";

export function meta() {
  return [{ title: "My Notes — AlgoUniversity" }];
}

function formatTimestamp(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) return `${h}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function groupByLesson(notes: VideoNote[]): { lessonId: number; lessonTitle: string; notes: VideoNote[] }[] {
  const map = new Map<number, { lessonId: number; lessonTitle: string; notes: VideoNote[] }>();
  for (const note of notes) {
    if (!map.has(note.lessonId)) {
      map.set(note.lessonId, { lessonId: note.lessonId, lessonTitle: note.lessonTitle, notes: [] });
    }
    map.get(note.lessonId)!.notes.push(note);
  }
  return Array.from(map.values());
}

export default function NotesDiaryPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  const [notes, setNotes] = useState<VideoNote[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cohortName, setCohortName] = useState("");

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/notes`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    const load = async () => {
      try {
        const [diaryData, curriculumData] = await Promise.all([
          api.getNotesDiary(slug),
          api.getCurriculum(slug),
        ]);
        setNotes(diaryData.notes);
        setCohortName(curriculumData.cohort.name);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load notes");
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, [isAuthenticated, slug]);

  const handleDelete = async (note: VideoNote) => {
    await api.deleteLessonNote(slug!, note.lessonId, note.id);
    setNotes((prev) => prev.filter((n) => n.id !== note.id));
  };

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <CohortPageNav slug={slug!} cohortName="" activeTab="notes" />
        <div className="flex-1 flex items-center justify-center">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <CohortPageNav slug={slug!} cohortName="" activeTab="notes" />
        <div className="flex-1 flex flex-col items-center justify-center gap-4">
          <p className="text-red-500">{error}</p>
          <Link to={`/cohort/${slug}/curriculum`} className="text-sm text-primary hover:underline flex items-center gap-1">
            <ArrowLeft className="w-4 h-4" /> Back to Curriculum
          </Link>
        </div>
      </div>
    );
  }

  const grouped = groupByLesson(notes);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <CohortPageNav slug={slug!} cohortName={cohortName} activeTab="notes" />

      <main className="flex-1">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-foreground flex items-center gap-2 mb-1">
              <StickyNote className="w-6 h-6 text-primary" />
              My Notes Diary
            </h1>
            <p className="text-sm text-muted">
              {notes.length === 0
                ? "No notes yet. Start taking notes while watching lessons."
                : `${notes.length} note${notes.length !== 1 ? "s" : ""} across ${grouped.length} lesson${grouped.length !== 1 ? "s" : ""}`}
            </p>
          </div>

          {notes.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-24 text-center">
              <BookOpen className="w-12 h-12 text-muted mb-4" />
              <h2 className="text-lg font-semibold text-foreground mb-2">No notes yet</h2>
              <p className="text-muted text-sm mb-4">
                Click "Add Note" while watching a video to capture moments for later review.
              </p>
              <Link
                to={`/cohort/${slug}/curriculum`}
                className="text-sm text-primary hover:underline flex items-center gap-1"
              >
                <ArrowLeft className="w-4 h-4" /> Go to Curriculum
              </Link>
            </div>
          ) : (
            <div className="space-y-8">
              {grouped.map((group) => (
                <div key={group.lessonId}>
                  {/* Lesson heading with link */}
                  <div className="flex items-center gap-2 mb-3">
                    <h2 className="text-base font-semibold text-foreground">{group.lessonTitle}</h2>
                    <Link
                      to={`/cohort/${slug}/curriculum?lesson=${group.lessonId}`}
                      className="text-xs text-primary hover:underline shrink-0"
                    >
                      Open lesson →
                    </Link>
                  </div>

                  <ul className="space-y-2">
                    {group.notes.map((note) => (
                      <li
                        key={note.id}
                        className="group flex items-start gap-3 rounded-lg border border-border bg-surface-1 px-4 py-3 hover:bg-surface-2 transition-colors"
                      >
                        {/* Timestamp chip — deep-links to lesson at that moment */}
                        <Link
                          to={`/cohort/${slug}/curriculum?lesson=${note.lessonId}&t=${Math.floor(note.timestamp)}`}
                          className="shrink-0 text-[11px] font-mono font-semibold text-primary bg-primary/10 hover:bg-primary/20 rounded px-1.5 py-0.5 transition-colors mt-0.5"
                          title="Jump to this moment in the lesson"
                        >
                          {formatTimestamp(note.timestamp)}
                        </Link>
                        <p className="flex-1 text-sm text-foreground leading-snug break-words">{note.content}</p>
                        <button
                          onClick={() => handleDelete(note)}
                          className="shrink-0 opacity-0 group-hover:opacity-100 text-muted hover:text-red-500 transition-all"
                          title="Delete note"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
