// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect } from "react";
import { Link, useParams, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type BookmarkedLesson } from "~/lib/api";
import { ArrowLeft, Bookmark, Loader2, PlayCircle, ArrowRight } from "lucide-react";
import { CohortPageNav } from "~/components/CohortPageNav";

export function meta() {
  return [{ title: "Saved Lessons — AlgoUniversity" }];
}

export default function BookmarksPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [bookmarks, setBookmarks] = useState<BookmarkedLesson[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cohortName, setCohortName] = useState("");

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/bookmarks`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    const load = async () => {
      try {
        const [bookmarksData, curriculumData] = await Promise.all([
          api.getBookmarks(),
          api.getCurriculum(slug),
        ]);
        setBookmarks(bookmarksData.bookmarks.filter(b => b.cohortSlug === slug));
        setCohortName(curriculumData.cohort.name);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load bookmarks");
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, [isAuthenticated, slug]);

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <CohortPageNav slug={slug!} cohortName="" activeTab="bookmarks" />
        <div className="flex-1 flex items-center justify-center">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <CohortPageNav slug={slug!} cohortName="" activeTab="bookmarks" />
        <div className="flex-1 flex flex-col items-center justify-center gap-4">
          <p className="text-red-500">{error}</p>
          <Link to={`/cohort/${slug}/hub`} className="text-sm text-primary hover:underline flex items-center gap-1">
            <ArrowLeft className="w-4 h-4" /> Back to Hub
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <CohortPageNav slug={slug!} cohortName={cohortName} activeTab="bookmarks" />

      <main className="flex-1">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-foreground flex items-center gap-2 mb-1">
              <Bookmark className="w-6 h-6 text-primary" />
              Saved Lessons
            </h1>
            <p className="text-muted">
              Quickly revisit lessons you've bookmarked for later.
            </p>
          </div>

          {bookmarks.length === 0 ? (
            <div className="rounded-2xl border border-border bg-surface-1 p-12 text-center">
              <div className="w-16 h-16 rounded-full bg-surface-2 flex items-center justify-center mx-auto mb-4">
                <Bookmark className="w-8 h-8 text-muted" />
              </div>
              <h3 className="text-xl font-semibold text-foreground mb-2">
                No saved lessons
              </h3>
              <p className="text-muted max-w-sm mx-auto mb-6">
                You haven't bookmarked any lessons in this course yet.
              </p>
              <Link to={`/cohort/${slug}/curriculum`}>
                <button className="inline-flex items-center gap-2 bg-primary hover:bg-primary/90 text-white font-semibold text-sm px-6 py-2.5 rounded-xl transition-colors">
                  Go to Curriculum
                </button>
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {bookmarks.map((bookmark) => (
                <div key={bookmark.id} className="flex flex-col rounded-xl border border-border bg-surface-1 p-5 hover:border-primary/50 transition-colors h-full">
                  <div className="flex items-start gap-4 mb-4 flex-1">
                    <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-red-500/10 to-red-500/5 border border-red-500/20 flex items-center justify-center shrink-0">
                      <PlayCircle className="w-6 h-6 text-red-500" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-base font-bold text-foreground line-clamp-2">
                        {bookmark.lessonTitle}
                      </h3>
                      <p className="text-xs text-muted mt-1 truncate">
                        {bookmark.cohortName}
                      </p>
                    </div>
                  </div>

                  <Link
                    to={`/cohort/${slug}/curriculum?lesson=${bookmark.lessonId}`}
                    className="block w-full mt-auto"
                  >
                    <button className="w-full inline-flex items-center justify-center gap-1.5 text-sm font-semibold text-primary bg-primary/10 hover:bg-primary/20 px-4 py-2.5 rounded-xl transition-colors">
                      Review Lesson
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
