// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { ArrowLeft, BookOpen, Download, Loader2, Printer, Search, StickyNote, Trash2 } from "lucide-react";
import { CohortPageNav } from "~/components/CohortPageNav";
import { Markdown } from "~/components/ctf/Markdown";
import { useAuth } from "~/lib/auth";
import { api, type VideoNote } from "~/lib/api";
import { buildNotesMarkdown, formatNoteTimestamp, groupNotesByLesson, parseNoteTags } from "~/lib/notes";

const MarkdownNoteEditor = lazy(() =>
  import("~/components/MarkdownNoteEditor").then((module) => ({ default: module.MarkdownNoteEditor })),
);

export function meta() {
  return [{ title: "My Notes — AlgoUniversity" }];
}

function downloadMarkdown(filename: string, markdown: string) {
  const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
}

function safeFilename(value: string) {
  return value.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "notes";
}

export default function NotesDiaryPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [notes, setNotes] = useState<VideoNote[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [cohortName, setCohortName] = useState("");
  const [searchText, setSearchText] = useState("");
  const [selectedTag, setSelectedTag] = useState("");
  const [editingNoteId, setEditingNoteId] = useState<number | null>(null);
  const [draftContent, setDraftContent] = useState("");
  const [draftTags, setDraftTags] = useState("");
  const [savingNoteId, setSavingNoteId] = useState<number | null>(null);
  const [printLessonId, setPrintLessonId] = useState<number | null>(null);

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
    void load();
  }, [isAuthenticated, slug]);

  const allGroups = useMemo(() => groupNotesByLesson(notes), [notes]);
  const availableTags = useMemo(
    () => Array.from(new Set(notes.flatMap((note) => note.tags ?? []))).sort((a, b) => a.localeCompare(b)),
    [notes],
  );
  const filteredNotes = useMemo(() => {
    const query = searchText.trim().toLocaleLowerCase();
    return notes.filter((note) => {
      if (selectedTag && !(note.tags ?? []).includes(selectedTag)) return false;
      if (!query) return true;
      return [note.content, note.lessonTitle, ...(note.tags ?? [])]
        .some((value) => value.toLocaleLowerCase().includes(query));
    });
  }, [notes, searchText, selectedTag]);
  const filteredGroups = useMemo(() => groupNotesByLesson(filteredNotes), [filteredNotes]);

  const startEditing = (note: VideoNote) => {
    setActionError(null);
    setEditingNoteId(note.id);
    setDraftContent(note.content);
    setDraftTags((note.tags ?? []).join(", "));
  };

  const saveNote = async (note: VideoNote) => {
    if (!draftContent.trim()) {
      setActionError("A note cannot be empty.");
      return;
    }
    setSavingNoteId(note.id);
    setActionError(null);
    try {
      const { note: updatedNote } = await api.updateLessonNote(slug!, note.lessonId, note.id, {
        content: draftContent,
        tags: parseNoteTags(draftTags),
      });
      setNotes((current) => current.map((item) => item.id === updatedNote.id ? updatedNote : item));
      setEditingNoteId(null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to save note");
    } finally {
      setSavingNoteId(null);
    }
  };

  const deleteNote = async (note: VideoNote) => {
    const noteIndex = notes.findIndex((item) => item.id === note.id);
    setActionError(null);
    setNotes((current) => current.filter((item) => item.id !== note.id));
    try {
      await api.deleteLessonNote(slug!, note.lessonId, note.id);
    } catch (err) {
      setNotes((current) => {
        if (current.some((item) => item.id === note.id)) return current;
        const restored = [...current];
        restored.splice(Math.max(0, Math.min(noteIndex, restored.length)), 0, note);
        return restored;
      });
      setActionError(err instanceof Error ? err.message : "Failed to delete note");
    }
  };

  const printNotes = (lessonId?: number) => {
    setPrintLessonId(lessonId ?? null);
    window.setTimeout(() => {
      window.print();
      setPrintLessonId(null);
    }, 100);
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
        <Link to={`/cohort/${slug}/curriculum`} className="text-sm text-primary hover:underline flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" /> Back to Curriculum
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <style>{`
        .print-notes { display: none; }
        @media print {
          body { background: white !important; color: black !important; }
          .print-notes { display: block !important; padding: 24px; color: #000 !important; }
          .print-notes * { color: #000 !important; }
          .print-notes pre { background: #f3f4f6 !important; border: 1px solid #d1d5db !important; }
          .print-notes .print-group[hidden] { display: none !important; }
          .notes-screen { display: none !important; }
        }
      `}</style>
      <div className="notes-screen">
        <CohortPageNav slug={slug!} cohortName={cohortName} activeTab="notes" />
        <main className="flex-1">
          <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
            <header className="mb-6">
              <div className="mb-1 flex items-center justify-between gap-3">
                <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
                  <StickyNote className="w-6 h-6 text-primary" />
                  My Notes Diary
                </h1>
                {notes.length > 0 && (
                  <div className="flex shrink-0 gap-2">
                    <button
                      onClick={() => downloadMarkdown(`${safeFilename(cohortName)}-notes.md`, buildNotesMarkdown(cohortName, notes))}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-xs text-foreground hover:bg-surface-2"
                    >
                      <Download className="h-4 w-4" /> Export Markdown
                    </button>
                    <button
                      onClick={() => printNotes()}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-xs text-foreground hover:bg-surface-2"
                      title="Choose Save as PDF in the print dialog"
                    >
                      <Printer className="h-4 w-4" /> Export PDF
                    </button>
                  </div>
                )}
              </div>
              <p className="text-sm text-muted">
                {notes.length === 0
                  ? "No notes yet. Start taking notes while watching lessons."
                  : `${notes.length} note${notes.length !== 1 ? "s" : ""} across ${allGroups.length} lesson${allGroups.length !== 1 ? "s" : ""}`}
              </p>
            </header>

            {notes.length > 0 && (
              <div className="mb-6 flex flex-col gap-3 sm:flex-row">
                <label className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                  <input
                    type="search"
                    value={searchText}
                    onChange={(event) => setSearchText(event.target.value)}
                    placeholder="Search notes, lessons, and tags"
                    aria-label="Search notes"
                    className="w-full rounded-lg border border-border bg-background py-2 pl-9 pr-3 text-sm text-foreground"
                  />
                </label>
                <label className="flex items-center gap-2 text-sm text-muted">
                  <span>Tag</span>
                  <select
                    value={selectedTag}
                    onChange={(event) => setSelectedTag(event.target.value)}
                    aria-label="Filter by tag"
                    className="rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground"
                  >
                    <option value="">All tags</option>
                    {availableTags.map((tag) => <option key={tag} value={tag}>{tag}</option>)}
                  </select>
                </label>
              </div>
            )}

            {actionError && <p role="alert" className="mb-4 text-sm text-red-500">{actionError}</p>}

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
            ) : filteredGroups.length === 0 ? (
              <p className="rounded-lg border border-border bg-surface-1 p-6 text-center text-sm text-muted">
                No notes match this search or tag.
              </p>
            ) : (
              <div className="space-y-8">
                {filteredGroups.map((group) => {
                  const fullGroup = allGroups.find((item) => item.lessonId === group.lessonId)!;
                  return (
                    <section key={group.lessonId} className="note-group">
                      <div className="mb-3 flex flex-wrap items-center gap-2">
                        <h2 className="text-base font-semibold text-foreground">{group.lessonTitle}</h2>
                        <Link
                          to={`/cohort/${slug}/curriculum?lesson=${group.lessonId}`}
                          className="text-xs text-primary hover:underline"
                        >
                          Open lesson →
                        </Link>
                        <div className="ml-auto flex gap-2">
                          <button
                            onClick={() => downloadMarkdown(
                              `${safeFilename(group.lessonTitle)}-notes.md`,
                              buildNotesMarkdown(cohortName, fullGroup.notes, group.lessonTitle),
                            )}
                            className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-xs text-muted hover:text-foreground"
                          >
                            <Download className="h-3.5 w-3.5" /> Markdown
                          </button>
                          <button
                            onClick={() => printNotes(group.lessonId)}
                            className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-xs text-muted hover:text-foreground"
                            title="Choose Save as PDF in the print dialog"
                          >
                            <Printer className="h-3.5 w-3.5" /> PDF
                          </button>
                        </div>
                      </div>

                      <ul className="space-y-3">
                        {group.notes.map((note) => (
                          <li key={note.id} className="rounded-lg border border-border bg-surface-1 px-4 py-3">
                            {editingNoteId === note.id ? (
                              <div className="space-y-3">
                                <Suspense fallback={<p className="text-xs text-muted">Loading editor…</p>}>
                                  <MarkdownNoteEditor value={draftContent} onChange={setDraftContent} rows={7} />
                                </Suspense>
                                <label className="block text-xs text-muted">
                                  Tags (comma-separated)
                                  <input
                                    value={draftTags}
                                    onChange={(event) => setDraftTags(event.target.value)}
                                    placeholder="e.g. algorithms, review"
                                    className="mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground"
                                  />
                                </label>
                                <div className="flex justify-end gap-2">
                                  <button onClick={() => setEditingNoteId(null)} className="rounded-md border border-border px-3 py-1.5 text-xs text-muted">
                                    Cancel
                                  </button>
                                  <button
                                    onClick={() => void saveNote(note)}
                                    disabled={savingNoteId === note.id}
                                    className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
                                  >
                                    {savingNoteId === note.id ? "Saving…" : "Save note"}
                                  </button>
                                </div>
                              </div>
                            ) : (
                              <>
                                <div className="mb-2 flex items-start gap-3">
                                  <Link
                                    to={`/cohort/${slug}/curriculum?lesson=${note.lessonId}&t=${Math.floor(note.timestamp)}`}
                                    className="mt-0.5 shrink-0 rounded bg-primary/10 px-1.5 py-0.5 text-[11px] font-mono font-semibold text-primary"
                                    title="Jump to this moment in the lesson"
                                  >
                                    {formatNoteTimestamp(note.timestamp)}
                                  </Link>
                                  <div className="min-w-0 flex-1">
                                    <Markdown text={note.content} className="text-foreground" />
                                    {(note.tags ?? []).length > 0 && (
                                      <div className="mt-3 flex flex-wrap gap-1.5">
                                        {note.tags.map((tag) => (
                                          <button
                                            key={tag}
                                            onClick={() => setSelectedTag(tag)}
                                            className="rounded-full bg-primary/10 px-2 py-0.5 text-xs text-primary hover:bg-primary/20"
                                          >
                                            #{tag}
                                          </button>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                </div>
                                <div className="flex justify-end gap-3 border-t border-border pt-2">
                                  <button onClick={() => startEditing(note)} className="text-xs text-primary hover:underline">
                                    Edit
                                  </button>
                                  <button
                                    onClick={() => void deleteNote(note)}
                                    className="inline-flex items-center gap-1 text-xs text-muted hover:text-red-500"
                                    title="Delete note immediately"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" /> Delete
                                  </button>
                                </div>
                              </>
                            )}
                          </li>
                        ))}
                      </ul>
                    </section>
                  );
                })}
              </div>
            )}
          </div>
        </main>
      </div>
      <div className="print-notes">
        <h1 className="mb-2 text-2xl font-bold">{cohortName} — Notes</h1>
        {allGroups
          .filter((group) => printLessonId === null || printLessonId === group.lessonId)
          .map((group) => (
            <section key={group.lessonId} className="print-group mb-8 border-b border-gray-300 pb-4">
              <h2 className="mb-3 text-xl font-semibold">{group.lessonTitle}</h2>
              {group.notes.map((note) => (
                <article key={note.id} className="mb-4">
                  <h3 className="font-semibold">{formatNoteTimestamp(note.timestamp)}</h3>
                  <Markdown text={note.content} className="text-black" />
                  {(note.tags ?? []).length > 0 && <p className="mt-1 text-sm">Tags: {note.tags.join(", ")}</p>}
                </article>
              ))}
            </section>
          ))}
      </div>
    </div>
  );
}
