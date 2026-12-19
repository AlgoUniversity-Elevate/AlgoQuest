// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { Loader2, Pin, Send } from "lucide-react";
import { CohortPageNav } from "~/components/CohortPageNav";
import { useAuth } from "~/lib/auth";
import { api, type CommunityThread } from "~/lib/api";

export function meta() {
  return [{ title: "Community — AlgoUniversity" }];
}

export default function CohortCommunityPage() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const [threads, setThreads] = useState<CommunityThread[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [kind, setKind] = useState("discussion");
  const [replyBodies, setReplyBodies] = useState<Record<number, string>>({});
  const isStaff = (user as { is_staff?: boolean } | null)?.is_staff === true;

  useEffect(() => {
    if (!authLoading && !isAuthenticated) navigate(`/signin?redirect=/cohort/${slug}/community`);
  }, [authLoading, isAuthenticated, navigate, slug]);

  const load = () => {
    if (!isAuthenticated || !slug) return;
    setLoading(true);
    api.getCommunityThreads(slug).then((res) => setThreads(res.threads)).catch((e) => setError(e instanceof Error ? e.message : "Failed to load community"))
      .finally(() => setLoading(false));
  };

  useEffect(load, [isAuthenticated, slug]);

  const createThread = async () => {
    if (!slug || !title.trim() || !body.trim()) return;
    const res = await api.createCommunityThread(slug, { title, body, kind });
    setThreads((current) => [res.thread, ...current]);
    setTitle("");
    setBody("");
  };

  const createReply = async (threadId: number) => {
    if (!slug) return;
    const replyBody = replyBodies[threadId]?.trim();
    if (!replyBody) return;
    const res = await api.createCommunityReply(slug, threadId, replyBody);
    setThreads((current) => current.map((thread) => thread.id === threadId ? { ...thread, replies: [...thread.replies, res.reply] } : thread));
    setReplyBodies((current) => ({ ...current, [threadId]: "" }));
  };

  const pin = async (threadId: number) => {
    if (!slug) return;
    const res = await api.pinCommunityThread(slug, threadId);
    setThreads((current) => current.map((thread) => thread.id === threadId ? res.thread : thread).sort((a, b) => Number(b.isPinned) - Number(a.isPinned)));
  };

  const accept = async (threadId: number, replyId: number) => {
    if (!slug) return;
    const thread = threads.find((item) => item.id === threadId);
    const res = await api.acceptCommunityReply(slug, threadId, thread?.acceptedReplyId === replyId ? null : replyId);
    setThreads((current) => current.map((item) => item.id === threadId ? res.thread : item));
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <CohortPageNav slug={slug!} cohortName="" activeTab="community" />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <h1 className="text-3xl font-bold">Cohort Community</h1>
        {loading ? <Loader2 className="mt-8 animate-spin" /> : error ? <p className="mt-6 text-red-400">{error}</p> : (
          <div className="mt-6 grid gap-6">
            <section className="rounded-lg border border-border p-4">
              <h2 className="font-semibold">New thread</h2>
              <input className="mt-3 w-full rounded border border-border bg-background p-2" placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
              <textarea className="mt-2 w-full rounded border border-border bg-background p-2" placeholder="Message" value={body} onChange={(e) => setBody(e.target.value)} />
              <div className="mt-2 flex gap-2">
                <select className="rounded border border-border bg-background p-2" value={kind} onChange={(e) => setKind(e.target.value)}>
                  <option value="discussion">Discussion</option><option value="question">Question</option>
                  {isStaff && <option value="announcement">Announcement</option>}
                </select>
                <button className="rounded bg-primary px-4 py-2 text-primary-foreground" onClick={createThread}>Post</button>
              </div>
            </section>
            {threads.map((thread) => (
              <article key={thread.id} className="rounded-lg border border-border p-4">
                <div className="flex items-center gap-2">
                  {thread.isPinned && <Pin className="h-4 w-4" />}
                  <h2 className="text-xl font-semibold">{thread.title}</h2>
                  {isStaff && thread.kind === "announcement" && <button className="ml-auto text-sm underline" onClick={() => pin(thread.id)}>{thread.isPinned ? "Unpin" : "Pin"}</button>}
                </div>
                <p className="mt-2 whitespace-pre-wrap">{thread.body}</p>
                <div className="mt-4 space-y-2">
                  {thread.replies.map((reply) => (
                    <div key={reply.id} className={`rounded p-3 ${thread.acceptedReplyId === reply.id ? "border border-emerald-500" : "bg-muted/30"}`}>
                      <p className="text-sm">{reply.body}</p>
                      <button className="mt-1 text-xs underline" onClick={() => accept(thread.id, reply.id)}>{thread.acceptedReplyId === reply.id ? "Accepted — remove" : "Mark accepted"}</button>
                    </div>
                  ))}
                </div>
                <div className="mt-3 flex gap-2">
                  <input className="flex-1 rounded border border-border bg-background p-2" placeholder="Reply" value={replyBodies[thread.id] || ""} onChange={(e) => setReplyBodies((current) => ({ ...current, [thread.id]: e.target.value }))} />
                  <button aria-label="Send reply" onClick={() => createReply(thread.id)}><Send className="h-5 w-5" /></button>
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
