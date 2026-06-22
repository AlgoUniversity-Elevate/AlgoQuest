"use client";

import { useState, useEffect } from "react";
import {
  MessageSquare, ChevronUp, ChevronDown,
  Loader2, Send, ThumbsUp, Pin, Trash2,
} from "lucide-react";
import { api, type LessonPost } from "~/lib/api";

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

interface LectureThreadProps {
  lessonId: number;
  cohortSlug: string;
  /** When true, removes the max-height cap on the post list (for full-page view) */
  fullPage?: boolean;
}

export function LectureThread({ lessonId, cohortSlug, fullPage = false }: LectureThreadProps) {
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
    setPosts([]);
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
      {/* Header */}
      <div className="flex items-center gap-2 mb-4">
        <MessageSquare className="w-4 h-4 text-foreground" />
        <span className="text-base font-semibold text-foreground">Lecture Thread</span>
        {posts.length > 0 && (
          <span className="text-xs font-normal text-muted">({posts.length})</span>
        )}
      </div>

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
        <div className={fullPage ? "overflow-y-auto" : "max-h-[350px] overflow-y-auto overflow-x-hidden"}>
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

                      {/* Actions */}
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
    </div>
  );
}
