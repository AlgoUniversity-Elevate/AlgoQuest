// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  Calendar,
  CalendarCheck,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Loader2,
  Lock,
  MessageSquare,
  Plus,
  RefreshCw,
  Settings,
  Star,
  Trash2,
  Video,
  X,
} from "lucide-react";
import { CohortPageNav } from "~/components/CohortPageNav";
import { useAuth } from "~/lib/auth";
import {
  api,
  type Cohort,
  type Enrollment,
  type MentorAvailabilityOverride,
  type MentorAvailabilityRule,
  type MentorProfile,
  type MentorSession,
  type MentorSlot,
} from "~/lib/api";
import {
  formatSessionDateTime,
  formatSlotTimeRange,
  groupSlotsByLocalDate,
  SESSION_STATUS_META,
  toIsoDate,
  WEEKDAY_LABELS,
} from "~/lib/mentorship";

export function meta() {
  return [{ title: "1:1 Mentor Sessions — AlgoQuest" }];
}

type PageTab = "book" | "sessions" | "availability";

export default function CohortMentorsPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  const [cohort, setCohort] = useState<Cohort | null>(null);
  const [isEnrolled, setIsEnrolled] = useState(false);
  const [mentors, setMentors] = useState<MentorProfile[]>([]);
  const [isMentor, setIsMentor] = useState(false);
  const [calendarFeedUrl, setCalendarFeedUrl] = useState<string | null>(null);
  const [sessions, setSessions] = useState<MentorSession[]>([]);
  const [activeTab, setActiveTab] = useState<PageTab>("book");
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Booking flow state
  const [selectedMentor, setSelectedMentor] = useState<MentorProfile | null>(null);
  const [slots, setSlots] = useState<MentorSlot[]>([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [selectedSlot, setSelectedSlot] = useState<MentorSlot | null>(null);
  const [topic, setTopic] = useState("");
  const [agenda, setAgenda] = useState("");
  const [bookingBusy, setBookingBusy] = useState(false);
  const [lastBookedSession, setLastBookedSession] = useState<MentorSession | null>(null);

  // Reschedule / Cancel / Notes / Feedback state
  const [reschedulingSession, setReschedulingSession] = useState<MentorSession | null>(null);
  const [rescheduleSlots, setRescheduleSlots] = useState<MentorSlot[]>([]);
  const [rescheduleLoading, setRescheduleLoading] = useState(false);
  const [expandedNotesId, setExpandedNotesId] = useState<number | null>(null);
  const [notesDraft, setNotesDraft] = useState({ student_notes: "", mentor_notes: "", action_items: "" });
  const [feedbackSessionId, setFeedbackSessionId] = useState<number | null>(null);
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [feedbackText, setFeedbackText] = useState("");

  // Mentor availability editor state
  const [availTimezone, setAvailTimezone] = useState("Asia/Kolkata");
  const [availMeetingUrl, setAvailMeetingUrl] = useState("");
  const [availBuffer, setAvailBuffer] = useState(10);
  const [availRules, setAvailRules] = useState<MentorAvailabilityRule[]>([]);
  const [availOverrides, setAvailOverrides] = useState<MentorAvailabilityOverride[]>([]);
  const [newOverrideDate, setNewOverrideDate] = useState("");
  const [newOverrideReason, setNewOverrideReason] = useState("");
  const [availSaving, setAvailSaving] = useState(false);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/mentors`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  const loadData = async () => {
    if (!slug) return;
    try {
      const [cohortRes, enrollmentsRes, mentorsRes, sessionsRes] = await Promise.all([
        api.getCohortBySlug(slug),
        api.getEnrollments(),
        api.getMentors(slug),
        api.getMentorSessions({ cohort: slug }),
      ]);
      setCohort(cohortRes.cohort);
      const enrolled = enrollmentsRes.enrollments.some(
        (e: Enrollment) => e.cohortSlug === slug && (e.status === "active" || e.status === "completed"),
      );
      setIsEnrolled(enrolled);
      setMentors(mentorsRes.mentors);
      setIsMentor(mentorsRes.is_mentor);
      setCalendarFeedUrl(mentorsRes.student_calendar_feed_url);
      setSessions(sessionsRes.sessions);

      if (mentorsRes.mentors.length > 0 && !selectedMentor) {
        setSelectedMentor(mentorsRes.mentors[0]);
      }
      if (mentorsRes.is_mentor) {
        const av = await api.getMentorAvailability().catch(() => null);
        if (av) {
          setAvailTimezone(av.mentor.timezone);
          setAvailMeetingUrl(av.mentor.meeting_url);
          setAvailBuffer(av.mentor.buffer_minutes);
          setAvailRules(av.rules);
          setAvailOverrides(av.overrides);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load mentorship data");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isAuthenticated && slug) {
      loadData();
    }
  }, [isAuthenticated, slug]);

  const refreshSelectedMentorSlots = async (mentor: MentorProfile | null) => {
    if (!mentor) {
      setSlots([]);
      return;
    }
    setSlotsLoading(true);
    setSelectedSlot(null);
    try {
      const today = new Date();
      const end = new Date(today);
      end.setDate(end.getDate() + 13);
      const res = await api.getMentorSlots(mentor.id, toIsoDate(today), toIsoDate(end));
      setSlots(res.slots);
    } catch {
      setSlots([]);
    } finally {
      setSlotsLoading(false);
    }
  };

  useEffect(() => {
    refreshSelectedMentorSlots(selectedMentor);
  }, [selectedMentor]);

  const groupedSlots = useMemo(() => groupSlotsByLocalDate(slots), [slots]);
  const groupedRescheduleSlots = useMemo(() => groupSlotsByLocalDate(rescheduleSlots), [rescheduleSlots]);

  const handleBookSession = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMentor || !selectedSlot || !slug || !topic.trim()) return;
    setBookingBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.bookMentorSession({
        mentor_id: selectedMentor.id,
        cohort_slug: slug,
        start_time: selectedSlot.start_time,
        end_time: selectedSlot.end_time,
        topic: topic.trim(),
        student_agenda: agenda.trim(),
      });
      setLastBookedSession(res.session);
      setSessions((prev) => [...prev, res.session].sort((a, b) => a.start_time.localeCompare(b.start_time)));
      setSlots((prev) => prev.filter((s) => s.start_time !== selectedSlot.start_time));
      setSelectedSlot(null);
      setTopic("");
      setAgenda("");
      setNotice("1:1 session booked! Calendar invites (.ics) have been emailed to both you and your mentor.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not book session");
    } finally {
      setBookingBusy(false);
    }
  };

  const openReschedule = async (session: MentorSession) => {
    setReschedulingSession(session);
    setRescheduleLoading(true);
    try {
      const today = new Date();
      const end = new Date(today);
      end.setDate(end.getDate() + 13);
      const res = await api.getMentorSlots(session.mentor_id, toIsoDate(today), toIsoDate(end));
      setRescheduleSlots(res.slots);
    } catch {
      setRescheduleSlots([]);
    } finally {
      setRescheduleLoading(false);
    }
  };

  const handleConfirmReschedule = async (slot: MentorSlot) => {
    if (!reschedulingSession) return;
    setError(null);
    try {
      const res = await api.rescheduleMentorSession(reschedulingSession.id, {
        start_time: slot.start_time,
        end_time: slot.end_time,
      });
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
      setReschedulingSession(null);
      refreshSelectedMentorSlots(selectedMentor);
      setNotice("Session rescheduled. Updated calendar invites have been emailed to both parties.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reschedule session");
    }
  };

  const handleCancelSession = async (session: MentorSession) => {
    const reason = window.prompt("Optional cancellation reason (click Cancel to keep session):");
    if (reason === null) return;
    setError(null);
    try {
      const res = await api.cancelMentorSession(session.id, reason);
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
      refreshSelectedMentorSlots(selectedMentor);
      setNotice("Session cancelled. Calendar cancellation notices have been emailed to both parties.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to cancel session");
    }
  };

  const openNotesEditor = (session: MentorSession) => {
    if (expandedNotesId === session.id) {
      setExpandedNotesId(null);
      return;
    }
    setExpandedNotesId(session.id);
    setNotesDraft({
      student_notes: session.student_notes || "",
      mentor_notes: session.mentor_notes || "",
      action_items: (session.action_items || []).join("\n"),
    });
  };

  const handleSaveNotes = async (session: MentorSession, markCompleted = false) => {
    const isSessionMentor = user?.email === session.mentor_email;
    const payload: {
      student_notes?: string;
      mentor_notes?: string;
      action_items: string[];
      status?: "completed";
    } = {
      action_items: notesDraft.action_items
        .split("\n")
        .map((l) => l.trim())
        .filter(Boolean),
    };
    if (isSessionMentor) {
      payload.mentor_notes = notesDraft.mentor_notes;
      if (markCompleted) payload.status = "completed";
    } else {
      payload.student_notes = notesDraft.student_notes;
    }
    try {
      const res = await api.updateMentorSessionNotes(session.id, payload);
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
      setExpandedNotesId(null);
      setNotice(markCompleted ? "Session marked as completed and notes saved." : "Session notes saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save notes");
    }
  };

  const handleSubmitFeedback = async (sessionId: number) => {
    try {
      const res = await api.submitMentorSessionFeedback(sessionId, {
        rating: feedbackRating,
        feedback: feedbackText.trim(),
      });
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
      setFeedbackSessionId(null);
      setFeedbackText("");
      setNotice("Thanks for your session feedback!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit feedback");
    }
  };

  const handleSaveAvailability = async () => {
    setAvailSaving(true);
    setError(null);
    try {
      const res = await api.updateMentorAvailability({
        timezone: availTimezone,
        meeting_url: availMeetingUrl,
        buffer_minutes: availBuffer,
        rules: availRules.map((r) => ({
          day_of_week: r.day_of_week,
          start_time: r.start_time,
          end_time: r.end_time,
          slot_duration_minutes: r.slot_duration_minutes,
          is_active: r.is_active,
        })),
      });
      setAvailRules(res.rules);
      refreshSelectedMentorSlots(selectedMentor);
      setNotice("Mentor availability updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save availability");
    } finally {
      setAvailSaving(false);
    }
  };

  const handleAddOverride = async () => {
    if (!newOverrideDate) return;
    try {
      const res = await api.createMentorOverride({
        date: newOverrideDate,
        is_unavailable: true,
        reason: newOverrideReason.trim(),
      });
      setAvailOverrides((prev) => [...prev, res.override]);
      setNewOverrideDate("");
      setNewOverrideReason("");
      setNotice("Date block added.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add override");
    }
  };

  const handleDeleteOverride = async (id: number) => {
    try {
      await api.deleteMentorOverride(id);
      setAvailOverrides((prev) => prev.filter((o) => o.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove override");
    }
  };

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!cohort) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-500 mb-4">{error ?? "Cohort not found."}</p>
          <Link to="/dashboard" className="text-primary underline text-sm">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <CohortPageNav slug={slug!} cohortName={cohort.name} activeTab="mentors" />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-foreground flex items-center gap-2.5">
              <CalendarCheck className="w-7 h-7 text-primary" />
              1:1 Mentor Sessions
            </h1>
            <p className="text-sm text-muted mt-1">
              Book open mentor slots with automatic calendar invites, reminders, session notes, and feedback.
            </p>
          </div>

          <div className="flex items-center gap-1.5 bg-surface-1 border border-border rounded-xl p-1">
            <button
              type="button"
              onClick={() => setActiveTab("book")}
              className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                activeTab === "book" ? "bg-primary text-white" : "text-muted hover:text-foreground"
              }`}
            >
              Book a 1:1
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("sessions")}
              className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                activeTab === "sessions" ? "bg-primary text-white" : "text-muted hover:text-foreground"
              }`}
            >
              My Sessions ({sessions.length})
            </button>
            {isMentor && (
              <button
                type="button"
                onClick={() => setActiveTab("availability")}
                className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-colors inline-flex items-center gap-1.5 ${
                  activeTab === "availability" ? "bg-primary text-white" : "text-muted hover:text-foreground"
                }`}
              >
                <Settings className="w-3.5 h-3.5" />
                Availability
              </button>
            )}
          </div>
        </div>

        {!isEnrolled && (
          <div className="flex items-start gap-3 px-4 py-3.5 rounded-xl border border-yellow-500/25 bg-yellow-500/5 text-sm">
            <Lock className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
            <span className="text-muted">
              Active enrollment in {cohort.name} is required to book 1:1 mentor sessions.{" "}
              <Link to={`/cohort/${slug}`} className="text-yellow-500 underline">
                View plans →
              </Link>
            </span>
          </div>
        )}

        {error && (
          <div className="px-4 py-3 rounded-xl border border-red-500/30 bg-red-500/10 text-sm text-red-400 flex items-center justify-between">
            <span>{error}</span>
            <button type="button" onClick={() => setError(null)} aria-label="Dismiss error">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {notice && (
          <div className="px-4 py-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-sm text-emerald-400 flex items-center justify-between">
            <span className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              {notice}
            </span>
            <button type="button" onClick={() => setNotice(null)} aria-label="Dismiss notice">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {lastBookedSession && activeTab === "book" && (
          <div className="rounded-2xl border border-emerald-500/30 bg-surface-1 p-5 flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">Booking Confirmed</p>
              <p className="font-bold text-foreground mt-0.5">
                {lastBookedSession.topic} with {lastBookedSession.mentor_name}
              </p>
              <p className="text-sm text-muted">
                {formatSessionDateTime(lastBookedSession.start_time, lastBookedSession.end_time)}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <a
                href={lastBookedSession.google_calendar_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-2 rounded-lg bg-primary text-white hover:bg-primary/90"
              >
                <Calendar className="w-3.5 h-3.5" />
                Add to Google Calendar
                <ExternalLink className="w-3 h-3" />
              </a>
              <button
                type="button"
                onClick={() => api.downloadSessionIcs(lastBookedSession.id)}
                className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-2 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 text-foreground"
              >
                <Download className="w-3.5 h-3.5" />
                Download .ics
              </button>
            </div>
          </div>
        )}

        {/* ── TAB 1: BOOK A 1:1 ── */}
        {activeTab === "book" && (
          <div className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-6">
            <div className="space-y-3">
              <h2 className="text-xs font-semibold text-muted uppercase tracking-wider">Cohort Mentors</h2>
              {mentors.length === 0 ? (
                <div className="rounded-2xl border border-border bg-surface-1 p-6 text-sm text-muted">
                  No mentors are assigned to this cohort yet.
                </div>
              ) : (
                mentors.map((mentor) => {
                  const active = selectedMentor?.id === mentor.id;
                  return (
                    <button
                      key={mentor.id}
                      type="button"
                      onClick={() => setSelectedMentor(mentor)}
                      className={`w-full text-left rounded-2xl border p-4 transition-all ${
                        active
                          ? "border-primary bg-primary/5"
                          : "border-border bg-surface-1 hover:border-border/80 hover:bg-surface-2/50"
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className="w-11 h-11 rounded-full bg-primary/15 text-primary font-bold flex items-center justify-center shrink-0 overflow-hidden">
                          {mentor.avatar ? (
                            <img src={mentor.avatar} alt={mentor.name} className="w-full h-full object-cover" />
                          ) : (
                            mentor.name.slice(0, 2).toUpperCase()
                          )}
                        </div>
                        <div className="min-w-0">
                          <p className="font-bold text-foreground truncate">{mentor.name}</p>
                          <p className="text-xs text-muted line-clamp-2 mt-0.5">{mentor.headline || "Cohort Mentor"}</p>
                          <div className="flex flex-wrap gap-1 mt-2">
                            {(mentor.expertise_tags || []).slice(0, 3).map((tag) => (
                              <span
                                key={tag}
                                className="text-[11px] px-2 py-0.5 rounded-full bg-surface-2 text-muted border border-border"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    </button>
                  );
                })
              )}
            </div>

            <div className="rounded-2xl border border-border bg-surface-1 p-6 space-y-6">
              {selectedMentor ? (
                <>
                  <div className="border-b border-border pb-4">
                    <h2 className="text-lg font-bold text-foreground">{selectedMentor.name}</h2>
                    {selectedMentor.bio && <p className="text-sm text-muted mt-1">{selectedMentor.bio}</p>}
                    <p className="text-xs text-muted mt-2 inline-flex items-center gap-1.5">
                      <Clock className="w-3.5 h-3.5" />
                      {selectedMentor.default_session_duration_minutes} min sessions · Shown in your local timezone
                    </p>
                  </div>

                  <div>
                    <h3 className="text-sm font-semibold text-foreground mb-3">Open Slots (Next 14 Days)</h3>
                    {slotsLoading ? (
                      <div className="py-8 flex justify-center">
                        <Loader2 className="w-6 h-6 animate-spin text-primary" />
                      </div>
                    ) : groupedSlots.length === 0 ? (
                      <p className="text-sm text-muted py-4">
                        No open slots in the next 14 days. Check back later or choose another mentor.
                      </p>
                    ) : (
                      <div className="space-y-4 max-h-72 overflow-y-auto pr-1">
                        {groupedSlots.map((group) => (
                          <div key={group.dateKey}>
                            <p className="text-xs font-semibold text-muted uppercase tracking-wider mb-2">
                              {group.dateLabel}
                            </p>
                            <div className="flex flex-wrap gap-2">
                              {group.slots.map((slot) => {
                                const picked = selectedSlot?.start_time === slot.start_time;
                                return (
                                  <button
                                    key={slot.start_time}
                                    type="button"
                                    disabled={!isEnrolled}
                                    onClick={() => setSelectedSlot(slot)}
                                    className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                                      picked
                                        ? "bg-primary text-white border-primary"
                                        : "bg-surface-2 text-foreground border-border hover:border-primary/60 disabled:opacity-50"
                                    }`}
                                  >
                                    {formatSlotTimeRange(slot.start_time, slot.end_time)}
                                  </button>
                                );
                              })}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {selectedSlot && isEnrolled && (
                    <form onSubmit={handleBookSession} className="border-t border-border pt-5 space-y-4">
                      <div className="text-sm font-medium text-foreground">
                        Selected:{" "}
                        <span className="text-primary">
                          {formatSessionDateTime(selectedSlot.start_time, selectedSlot.end_time)}
                        </span>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-muted mb-1">Session Topic *</label>
                        <input
                          type="text"
                          required
                          maxLength={200}
                          value={topic}
                          onChange={(e) => setTopic(e.target.value)}
                          placeholder="e.g., System design mock interview, Resume feedback, Graph DP doubts"
                          className="w-full rounded-xl border border-border bg-background px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-muted mb-1">
                          Agenda / Context (optional)
                        </label>
                        <textarea
                          rows={3}
                          value={agenda}
                          onChange={(e) => setAgenda(e.target.value)}
                          placeholder="Share links, questions, or specific goals for the call..."
                          className="w-full rounded-xl border border-border bg-background px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                        />
                      </div>
                      <button
                        type="submit"
                        disabled={bookingBusy || !topic.trim()}
                        className="inline-flex items-center gap-2 bg-primary hover:bg-primary/90 disabled:opacity-50 text-white font-semibold text-sm px-5 py-2.5 rounded-xl transition-colors"
                      >
                        {bookingBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <CalendarCheck className="w-4 h-4" />}
                        Confirm Booking & Send Calendar Invites
                      </button>
                    </form>
                  )}
                </>
              ) : (
                <p className="text-sm text-muted">Select a mentor to view available time slots.</p>
              )}
            </div>
          </div>
        )}

        {/* ── TAB 2: MY SESSIONS ── */}
        {activeTab === "sessions" && (
          <div className="space-y-4">
            {calendarFeedUrl && (
              <div className="rounded-xl border border-border bg-surface-1 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
                <span className="text-muted">
                  Subscribe to your live 1:1 calendar feed (.ics) in Google Calendar, Apple Calendar, or Outlook.
                </span>
                <button
                  type="button"
                  onClick={() => {
                    const fullUrl = `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}${calendarFeedUrl}`;
                    navigator.clipboard?.writeText(fullUrl);
                    setNotice("Calendar subscription URL copied to clipboard.");
                  }}
                  className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline"
                >
                  <Copy className="w-3.5 h-3.5" />
                  Copy iCal Feed URL
                </button>
              </div>
            )}

            {sessions.length === 0 ? (
              <div className="rounded-2xl border border-border bg-surface-1 p-8 text-center">
                <p className="text-sm text-muted mb-3">You haven&apos;t booked any 1:1 sessions yet.</p>
                <button
                  type="button"
                  onClick={() => setActiveTab("book")}
                  className="text-sm font-semibold text-primary hover:underline"
                >
                  Browse open mentor slots →
                </button>
              </div>
            ) : (
              sessions.map((session) => {
                const meta = SESSION_STATUS_META[session.status];
                const isSessionMentor = user?.email === session.mentor_email;
                return (
                  <div key={session.id} className="rounded-2xl border border-border bg-surface-1 p-5 space-y-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${meta.badgeClass}`}>
                            {meta.label}
                          </span>
                          <span className="text-xs text-muted">
                            {formatSessionDateTime(session.start_time, session.end_time)}
                          </span>
                        </div>
                        <h3 className="text-lg font-bold text-foreground mt-1.5">{session.topic}</h3>
                        <p className="text-sm text-muted">
                          {isSessionMentor ? `Student: ${session.student_name}` : `Mentor: ${session.mentor_name}`}
                        </p>
                        {session.student_agenda && (
                          <p className="text-xs text-muted mt-1">Agenda: {session.student_agenda}</p>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {session.meeting_url && session.status === "scheduled" && (
                          <a
                            href={session.meeting_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/25"
                          >
                            <Video className="w-3.5 h-3.5" />
                            Join Call
                          </a>
                        )}
                        {session.status !== "cancelled" && (
                          <>
                            <a
                              href={session.google_calendar_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 text-foreground"
                            >
                              <Calendar className="w-3.5 h-3.5" />
                              Google Cal
                            </a>
                            <button
                              type="button"
                              onClick={() => api.downloadSessionIcs(session.id)}
                              className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 text-foreground"
                            >
                              <Download className="w-3.5 h-3.5" />
                              .ics
                            </button>
                          </>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-border">
                      {session.status === "scheduled" && (
                        <>
                          <button
                            type="button"
                            onClick={() => openReschedule(session)}
                            className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-border hover:bg-surface-2 text-foreground"
                          >
                            <RefreshCw className="w-3.5 h-3.5" />
                            Reschedule
                          </button>
                          <button
                            type="button"
                            onClick={() => handleCancelSession(session)}
                            className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-red-500/30 text-red-400 hover:bg-red-500/10"
                          >
                            <X className="w-3.5 h-3.5" />
                            Cancel
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        onClick={() => openNotesEditor(session)}
                        className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-border hover:bg-surface-2 text-foreground"
                      >
                        <MessageSquare className="w-3.5 h-3.5" />
                        Notes & Action Items
                      </button>
                      {!isSessionMentor && session.status !== "cancelled" && (
                        <button
                          type="button"
                          onClick={() => {
                            setFeedbackSessionId(feedbackSessionId === session.id ? null : session.id);
                            setFeedbackRating(session.student_rating ?? 5);
                            setFeedbackText(session.student_feedback ?? "");
                          }}
                          className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border border-border hover:bg-surface-2 text-foreground"
                        >
                          <Star className="w-3.5 h-3.5 text-amber-400" />
                          {session.student_rating ? `Rated ${session.student_rating}/5` : "Leave Feedback"}
                        </button>
                      )}
                    </div>

                    {/* Inline Reschedule Panel */}
                    {reschedulingSession?.id === session.id && (
                      <div className="rounded-xl border border-primary/30 bg-background p-4 space-y-3">
                        <div className="flex items-center justify-between">
                          <p className="text-xs font-semibold text-foreground">Pick a new time slot</p>
                          <button type="button" onClick={() => setReschedulingSession(null)} className="text-muted hover:text-foreground">
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                        {rescheduleLoading ? (
                          <Loader2 className="w-5 h-5 animate-spin text-primary" />
                        ) : groupedRescheduleSlots.length === 0 ? (
                          <p className="text-xs text-muted">No open slots available in the next 14 days.</p>
                        ) : (
                          <div className="space-y-2 max-h-48 overflow-y-auto">
                            {groupedRescheduleSlots.map((g) => (
                              <div key={g.dateKey}>
                                <p className="text-[11px] font-semibold text-muted mb-1">{g.dateLabel}</p>
                                <div className="flex flex-wrap gap-1.5">
                                  {g.slots.map((slot) => (
                                    <button
                                      key={slot.start_time}
                                      type="button"
                                      onClick={() => handleConfirmReschedule(slot)}
                                      className="px-2.5 py-1 rounded-md text-xs border border-border bg-surface-2 hover:border-primary text-foreground"
                                    >
                                      {formatSlotTimeRange(slot.start_time, slot.end_time)}
                                    </button>
                                  ))}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Inline Notes Panel */}
                    {expandedNotesId === session.id && (
                      <div className="rounded-xl border border-border bg-background p-4 space-y-3">
                        {isSessionMentor ? (
                          <div>
                            <label className="block text-xs font-semibold text-muted mb-1">Mentor Notes</label>
                            <textarea
                              rows={3}
                              value={notesDraft.mentor_notes}
                              onChange={(e) => setNotesDraft((d) => ({ ...d, mentor_notes: e.target.value }))}
                              className="w-full rounded-lg border border-border bg-surface-1 px-3 py-2 text-sm text-foreground"
                            />
                          </div>
                        ) : (
                          <div>
                            <label className="block text-xs font-semibold text-muted mb-1">Your Session Notes</label>
                            <textarea
                              rows={3}
                              value={notesDraft.student_notes}
                              onChange={(e) => setNotesDraft((d) => ({ ...d, student_notes: e.target.value }))}
                              className="w-full rounded-lg border border-border bg-surface-1 px-3 py-2 text-sm text-foreground"
                            />
                          </div>
                        )}
                        {!isSessionMentor && session.mentor_notes && (
                          <div className="text-xs text-muted bg-surface-1 rounded-lg p-3 border border-border">
                            <span className="font-semibold text-foreground block mb-1">Mentor Notes:</span>
                            {session.mentor_notes}
                          </div>
                        )}
                        <div>
                          <label className="block text-xs font-semibold text-muted mb-1">
                            Action Items (one per line)
                          </label>
                          <textarea
                            rows={2}
                            value={notesDraft.action_items}
                            onChange={(e) => setNotesDraft((d) => ({ ...d, action_items: e.target.value }))}
                            className="w-full rounded-lg border border-border bg-surface-1 px-3 py-2 text-sm text-foreground"
                          />
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => handleSaveNotes(session, false)}
                            className="px-3.5 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold"
                          >
                            Save Notes
                          </button>
                          {isSessionMentor && session.status === "scheduled" && (
                            <button
                              type="button"
                              onClick={() => handleSaveNotes(session, true)}
                              className="px-3.5 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold"
                            >
                              Save & Mark Completed
                            </button>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Inline Feedback Panel */}
                    {feedbackSessionId === session.id && (
                      <div className="rounded-xl border border-border bg-background p-4 space-y-3">
                        <div className="flex items-center gap-1">
                          {[1, 2, 3, 4, 5].map((star) => (
                            <button
                              key={star}
                              type="button"
                              onClick={() => setFeedbackRating(star)}
                              aria-label={`Rate ${star} out of 5`}
                              className="p-1"
                            >
                              <Star
                                className={`w-5 h-5 ${
                                  star <= feedbackRating ? "text-amber-400 fill-amber-400" : "text-muted"
                                }`}
                              />
                            </button>
                          ))}
                        </div>
                        <textarea
                          rows={2}
                          value={feedbackText}
                          onChange={(e) => setFeedbackText(e.target.value)}
                          placeholder="How was your session? Any highlights or suggestions?"
                          className="w-full rounded-lg border border-border bg-surface-1 px-3 py-2 text-sm text-foreground"
                        />
                        <button
                          type="button"
                          onClick={() => handleSubmitFeedback(session.id)}
                          className="px-3.5 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold"
                        >
                          Submit Feedback
                        </button>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        )}

        {/* ── TAB 3: MENTOR AVAILABILITY ── */}
        {activeTab === "availability" && isMentor && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-border bg-surface-1 p-6 space-y-5">
              <h2 className="text-lg font-bold text-foreground">Weekly Availability & Settings</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Timezone (IANA)</label>
                  <input
                    type="text"
                    value={availTimezone}
                    onChange={(e) => setAvailTimezone(e.target.value)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Default Meeting Link</label>
                  <input
                    type="url"
                    value={availMeetingUrl}
                    onChange={(e) => setAvailMeetingUrl(e.target.value)}
                    placeholder="https://..."
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Buffer Between Calls (mins)</label>
                  <input
                    type="number"
                    min={0}
                    max={120}
                    value={availBuffer}
                    onChange={(e) => setAvailBuffer(Number(e.target.value))}
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground"
                  />
                </div>
              </div>

              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-foreground">Weekly Windows</h3>
                  <button
                    type="button"
                    onClick={() =>
                      setAvailRules((prev) => [
                        ...prev,
                        {
                          day_of_week: 0,
                          start_time: "18:00:00",
                          end_time: "20:00:00",
                          slot_duration_minutes: 30,
                          is_active: true,
                        },
                      ])
                    }
                    className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    Add Window
                  </button>
                </div>

                {availRules.map((rule, idx) => (
                  <div key={idx} className="grid grid-cols-2 sm:grid-cols-5 gap-2 items-center">
                    <select
                      value={rule.day_of_week}
                      onChange={(e) =>
                        setAvailRules((prev) =>
                          prev.map((r, i) => (i === idx ? { ...r, day_of_week: Number(e.target.value) } : r)),
                        )
                      }
                      className="rounded-lg border border-border bg-background px-2.5 py-2 text-xs text-foreground"
                    >
                      {WEEKDAY_LABELS.map((label, dayIdx) => (
                        <option key={label} value={dayIdx}>
                          {label}
                        </option>
                      ))}
                    </select>
                    <input
                      type="time"
                      value={rule.start_time.slice(0, 5)}
                      onChange={(e) =>
                        setAvailRules((prev) =>
                          prev.map((r, i) => (i === idx ? { ...r, start_time: `${e.target.value}:00` } : r)),
                        )
                      }
                      className="rounded-lg border border-border bg-background px-2.5 py-2 text-xs text-foreground"
                    />
                    <input
                      type="time"
                      value={rule.end_time.slice(0, 5)}
                      onChange={(e) =>
                        setAvailRules((prev) =>
                          prev.map((r, i) => (i === idx ? { ...r, end_time: `${e.target.value}:00` } : r)),
                        )
                      }
                      className="rounded-lg border border-border bg-background px-2.5 py-2 text-xs text-foreground"
                    />
                    <input
                      type="number"
                      min={15}
                      max={180}
                      value={rule.slot_duration_minutes}
                      onChange={(e) =>
                        setAvailRules((prev) =>
                          prev.map((r, i) =>
                            i === idx ? { ...r, slot_duration_minutes: Number(e.target.value) } : r,
                          ),
                        )
                      }
                      className="rounded-lg border border-border bg-background px-2.5 py-2 text-xs text-foreground"
                      title="Slot duration (minutes)"
                    />
                    <button
                      type="button"
                      onClick={() => setAvailRules((prev) => prev.filter((_, i) => i !== idx))}
                      className="inline-flex items-center justify-center p-2 text-red-400 hover:bg-red-500/10 rounded-lg"
                      aria-label="Remove window"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              <button
                type="button"
                disabled={availSaving}
                onClick={handleSaveAvailability}
                className="px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 disabled:opacity-50"
              >
                {availSaving ? "Saving..." : "Save Availability"}
              </button>
            </div>

            <div className="rounded-2xl border border-border bg-surface-1 p-6 space-y-4">
              <h2 className="text-lg font-bold text-foreground">Date Overrides (Blocked Days)</h2>
              <div className="flex flex-wrap gap-2">
                <input
                  type="date"
                  value={newOverrideDate}
                  onChange={(e) => setNewOverrideDate(e.target.value)}
                  className="rounded-lg border border-border bg-background px-3 py-2 text-xs text-foreground"
                />
                <input
                  type="text"
                  value={newOverrideReason}
                  onChange={(e) => setNewOverrideReason(e.target.value)}
                  placeholder="Reason (e.g., PTO, Travel)"
                  className="flex-1 min-w-[180px] rounded-lg border border-border bg-background px-3 py-2 text-xs text-foreground"
                />
                <button
                  type="button"
                  onClick={handleAddOverride}
                  className="px-3.5 py-2 rounded-lg bg-surface-2 hover:bg-surface-3 text-xs font-semibold text-foreground border border-border"
                >
                  Block Date
                </button>
              </div>
              {availOverrides.length > 0 && (
                <div className="space-y-2">
                  {availOverrides.map((ov) => (
                    <div
                      key={ov.id}
                      className="flex items-center justify-between px-3.5 py-2 rounded-lg bg-background border border-border text-xs"
                    >
                      <span>
                        <strong>{ov.date}</strong> · {ov.is_unavailable ? "Blocked" : "Extra"}{" "}
                        {ov.reason ? `— ${ov.reason}` : ""}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleDeleteOverride(ov.id)}
                        className="text-red-400 hover:underline"
                      >
                        Remove
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
