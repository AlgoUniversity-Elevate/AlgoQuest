"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { motion, AnimatePresence } from "framer-motion";
import {
  BookOpen, Flame, Calendar, Target, MapPin, Globe,
  LinkedinIcon, GithubIcon, Edit2, Lock, Check, ChevronDown,
  Loader2, ArrowLeft, Camera, Mail,
} from "lucide-react";
import { Container, Button, Card, CardContent, Badge, Input } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { api, type ProfileData, type ProfileEnrollment } from "~/lib/api";

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
  if (days < 365) return `${Math.floor(days / 30)} months ago`;
  return `${Math.floor(days / 365)} years ago`;
}

function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse bg-gray-800 rounded-xl ${className}`} />;
}

function CircularProgress({ percent, size = 72 }: { percent: number; size?: number }) {
  const strokeWidth = 5;
  const r = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * r;
  const offset = circumference - (Math.min(percent, 100) / 100) * circumference;

  return (
    <svg width={size} height={size} className="-rotate-90">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#1f2937" strokeWidth={strokeWidth} />
      <circle
        cx={size / 2} cy={size / 2} r={r} fill="none"
        stroke="#10b981"
        strokeWidth={strokeWidth}
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        strokeLinecap="round"
        style={{ transition: "stroke-dashoffset 1s ease-out" }}
      />
    </svg>
  );
}
function StatCard({
  icon, label, value, bg,
}: {
  icon: ReactNode; label: string; value: string; bg: string;
}) {
  return (
    <Card variant="glass">
      <CardContent className="p-5">
        <div className={`w-10 h-10 rounded-xl ${bg} flex items-center justify-center mb-3`}>
          {icon}
        </div>
        <p className="text-xl font-bold text-white mb-0.5">{value}</p>
        <p className="text-sm text-gray-400">{label}</p>
      </CardContent>
    </Card>
  );
}

function cellColor(count: number) {
  if (count === 0) return "bg-gray-800";
  if (count === 1) return "bg-emerald-900";
  if (count <= 3) return "bg-emerald-700";
  return "bg-emerald-500";
}

function ActivityHeatmap({ data }: { data: { date: string; count: number }[] }) {
  const countMap: Record<string, number> = {};
  data.forEach((d) => { countMap[d.date] = d.count; });

  const today = new Date();
  const start = new Date(today);
  start.setDate(start.getDate() - 180 - start.getDay()); // align to previous Sunday

  const weeks: { date: Date; count: number; future: boolean }[][] = [];
  const cursor = new Date(start);

  while (weeks.length < 27) {
    const week: { date: Date; count: number; future: boolean }[] = [];
    for (let d = 0; d < 7; d++) {
      const ds = cursor.toISOString().split("T")[0];
      week.push({ date: new Date(cursor), count: countMap[ds] || 0, future: cursor > today });
      cursor.setDate(cursor.getDate() + 1);
    }
    weeks.push(week);
    if (cursor > today && weeks.length >= 26) break;
  }

  const monthLabels: { label: string; col: number }[] = [];
  let lastMonth = -1;
  weeks.forEach((week, wi) => {
    const m = week[0].date.getMonth();
    if (m !== lastMonth) {
      monthLabels.push({ label: week[0].date.toLocaleString("default", { month: "short" }), col: wi });
      lastMonth = m;
    }
  });

  return (
    <div className="overflow-x-auto">
      <div className="inline-block min-w-max">
        {/* Month labels */}
        <div className="flex mb-1 ml-8">
          {weeks.map((_, wi) => {
            const ml = monthLabels.find((m) => m.col === wi);
            return (
              <div key={wi} className="w-[14px] shrink-0 text-[10px] text-gray-500 mr-0.5">
                {ml?.label ?? ""}
              </div>
            );
          })}
        </div>

        <div className="flex gap-0.5">
          {/* Day labels */}
          <div className="flex flex-col gap-0.5 mr-1">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d, i) => (
              <div key={d} className={`h-3 text-[10px] text-gray-600 flex items-center ${i % 2 !== 0 ? "" : "opacity-0"}`}>
                {d}
              </div>
            ))}
          </div>

          {/* Cells */}
          {weeks.map((week, wi) => (
            <div key={wi} className="flex flex-col gap-0.5">
              {week.map((day, di) => {
                const fmt = day.date.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
                const tip = day.count > 0 ? `${fmt} — ${day.count} lesson${day.count !== 1 ? "s" : ""}` : fmt;
                return (
                  <div
                    key={di}
                    title={tip}
                    className={`w-3 h-3 rounded-sm transition-colors ${day.future ? "opacity-0" : cellColor(day.count)} hover:ring-1 hover:ring-emerald-400`}
                  />
                );
              })}
            </div>
          ))}
        </div>

        {/* Legend */}
        <div className="flex items-center gap-1.5 mt-3 justify-end">
          <span className="text-[10px] text-gray-500 mr-0.5">Less</span>
          {[0, 1, 2, 4].map((c) => (
            <div key={c} className={`w-3 h-3 rounded-sm ${cellColor(c)}`} />
          ))}
          <span className="text-[10px] text-gray-500 ml-0.5">More</span>
        </div>
      </div>
    </div>
  );
}

function CourseProgressCard({ enrollment }: { enrollment: ProfileEnrollment }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-start gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-3 mb-3">
              <span className="text-2xl">{enrollment.cohortIcon || "📚"}</span>
              <div className="min-w-0">
                <h3 className="font-semibold text-white text-base leading-snug">{enrollment.cohortName}</h3>
                <div className="flex flex-wrap items-center gap-2 mt-1">
                  <Badge
                    variant={
                      enrollment.status === "active" ? "primary"
                      : enrollment.status === "completed" ? "success"
                      : "default"
                    }
                    size="sm"
                  >
                    {enrollment.status === "active" ? "Active" : enrollment.status === "completed" ? "Completed" : enrollment.status}
                  </Badge>
                  {enrollment.batchName && (
                    <span className="text-xs text-gray-400">
                      Batch: {enrollment.batchName}
                      {enrollment.batchStartDate &&
                        ` · Started ${new Date(enrollment.batchStartDate).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}`
                      }
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-1.5">
                <span className="text-gray-400">{enrollment.lessonsCompleted} of {enrollment.totalLessons} lessons</span>
                <span className="text-emerald-400 font-medium">{enrollment.progressPercent}%</span>
              </div>
              <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-emerald-700 to-emerald-400 rounded-full"
                  style={{ width: `${enrollment.progressPercent}%`, transition: "width 1s ease-out" }}
                />
              </div>
            </div>
          </div>

          <div className="relative shrink-0">
            <CircularProgress percent={enrollment.progressPercent} />
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-xs font-bold text-white">{Math.round(enrollment.progressPercent)}%</span>
            </div>
          </div>
        </div>

        <button
          onClick={() => setExpanded((e) => !e)}
          className="flex items-center gap-1 mt-4 text-xs text-gray-400 hover:text-white transition-colors"
        >
          <ChevronDown className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? "rotate-180" : ""}`} />
          {expanded ? "Hide modules" : "View modules"}
        </button>

        <AnimatePresence initial={false}>
          {expanded && (
            <motion.div
              key="modules"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
              <div className="mt-4 space-y-3">
                {enrollment.modules.map((mod) => {
                  const pct = mod.totalLessons > 0 ? (mod.lessonsCompleted / mod.totalLessons) * 100 : 0;
                  return (
                    <div key={mod.id} className="bg-gray-900 rounded-xl p-4">
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-sm font-medium text-white truncate mr-2">{mod.title}</span>
                        <span className="text-xs text-gray-400 shrink-0">{mod.lessonsCompleted}/{mod.totalLessons}</span>
                      </div>
                      <div className="h-1 bg-gray-800 rounded-full overflow-hidden mb-3">
                        <div className="h-full bg-emerald-600 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                      <div className="space-y-1.5">
                        {mod.lessons.map((lesson) => (
                          <div key={lesson.id} className="flex items-center gap-2 text-xs">
                            {lesson.completed ? (
                              <div className="w-3.5 h-3.5 rounded-full bg-emerald-500/20 flex items-center justify-center shrink-0">
                                <Check className="w-2.5 h-2.5 text-emerald-400" />
                              </div>
                            ) : (
                              <div className="w-3.5 h-3.5 rounded-full border border-gray-600 shrink-0" />
                            )}
                            <span className={`truncate ${lesson.completed ? "text-gray-300" : "text-gray-500"}`}>
                              {lesson.title}
                            </span>
                            <span className="ml-auto shrink-0 text-[10px] px-1.5 py-0.5 rounded-full bg-gray-800 text-gray-400">
                              {lesson.lessonType}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </CardContent>
    </Card>
  );
}
function Overview({
  profile,
  onEditProfile,
}: {
  profile: ProfileData;
  onEditProfile: () => void;
}) {
  const { user, stats, enrollments, activityHeatmap, recentActivity, badges } = profile;

  const joinDate = new Date(user.dateJoined).toLocaleDateString("en-US", {
    month: "long",
    year: "numeric",
  });

  const fadeUp = { hidden: { opacity: 0, y: 16 }, visible: { opacity: 1, y: 0 } };

  return (
    <div className="space-y-8">
      {/* Hero */}
      <motion.div variants={fadeUp} initial="hidden" animate="visible" transition={{ duration: 0.35 }}>
        <Card>
          <CardContent className="p-6 sm:p-8">
            <div className="flex flex-col sm:flex-row items-start gap-6">
              {/* Avatar */}
              <div className="shrink-0">
                {user.avatar ? (
                  <img
                    src={user.avatar}
                    alt={user.name}
                    className="w-20 h-20 rounded-full ring-4 ring-emerald-500/30 object-cover"
                  />
                ) : (
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-emerald-600 to-blue-600 flex items-center justify-center ring-4 ring-emerald-500/20">
                    <span className="text-2xl font-bold text-white">
                      {user.name.charAt(0).toUpperCase()}
                    </span>
                  </div>
                )}
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0 w-full">
                <div className="flex flex-wrap items-start justify-between gap-3 mb-1">
                  <div>
                    <h2 className="text-2xl font-bold text-white">{user.name}</h2>
                    <p className="text-gray-400 text-sm mt-0.5">{user.email}</p>
                  </div>
                  <Button variant="outline" size="sm" onClick={onEditProfile} className="gap-2 shrink-0">
                    <Edit2 className="w-3.5 h-3.5" />
                    Edit Profile
                  </Button>
                </div>

                {user.bio && (
                  <p className="text-gray-300 text-sm mt-3 leading-relaxed max-w-xl">{user.bio}</p>
                )}

                <div className="flex flex-wrap items-center gap-x-5 gap-y-2 mt-4 text-sm text-gray-400">
                  {user.location && (
                    <span className="flex items-center gap-1.5">
                      <MapPin className="w-3.5 h-3.5" />
                      {user.location}
                    </span>
                  )}
                  <span className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5" />
                    Joined {joinDate}
                  </span>
                  {user.linkedinUrl && (
                    <a
                      href={user.linkedinUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 text-blue-400 hover:text-blue-300 transition-colors"
                    >
                      <LinkedinIcon className="w-3.5 h-3.5" />
                      LinkedIn
                    </a>
                  )}
                  {user.githubUrl && (
                    <a
                      href={user.githubUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 hover:text-white transition-colors"
                    >
                      <GithubIcon className="w-3.5 h-3.5" />
                      GitHub
                    </a>
                  )}
                  {user.websiteUrl && (
                    <a
                      href={user.websiteUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 hover:text-white transition-colors"
                    >
                      <Globe className="w-3.5 h-3.5" />
                      Website
                    </a>
                  )}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Stats */}
      <motion.div
        variants={fadeUp}
        initial="hidden"
        animate="visible"
        transition={{ duration: 0.35, delay: 0.07 }}
        className="grid grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <StatCard
          icon={<BookOpen className="w-5 h-5 text-blue-400" />}
          bg="bg-blue-500/10"
          label="Lessons Completed"
          value={`${stats.lessonsCompleted} / ${stats.totalLessons}`}
        />
        <StatCard
          icon={<Flame className="w-5 h-5 text-orange-400" />}
          bg="bg-orange-500/10"
          label="Current Streak"
          value={`${stats.currentStreak} day${stats.currentStreak !== 1 ? "s" : ""}`}
        />
        <StatCard
          icon={<Calendar className="w-5 h-5 text-emerald-400" />}
          bg="bg-emerald-500/10"
          label="Active Days"
          value={String(stats.totalActiveDays)}
        />
        <StatCard
          icon={<Target className="w-5 h-5 text-purple-400" />}
          bg="bg-purple-500/10"
          label="MCQ Accuracy"
          value={stats.totalMcqAttempts > 0 ? `${stats.mcqAccuracy}%` : "N/A"}
        />
      </motion.div>

      {/* Course Progress */}
      {enrollments.length > 0 && (
        <motion.div
          variants={fadeUp}
          initial="hidden"
          animate="visible"
          transition={{ duration: 0.35, delay: 0.14 }}
        >
          <h2 className="text-xl font-semibold text-white mb-4">My Learning Journey</h2>
          <div className="space-y-4">
            {enrollments.map((e) => (
              <CourseProgressCard key={e.cohortSlug} enrollment={e} />
            ))}
          </div>
        </motion.div>
      )}

      {/* Activity Heatmap */}
      <motion.div
        variants={fadeUp}
        initial="hidden"
        animate="visible"
        transition={{ duration: 0.35, delay: 0.21 }}
      >
        <Card>
          <CardContent className="p-6">
            <div className="flex items-baseline justify-between mb-5">
              <h2 className="text-xl font-semibold text-white">Activity</h2>
              <span className="text-sm text-gray-400">Last 6 months</span>
            </div>
            <ActivityHeatmap data={activityHeatmap} />
          </CardContent>
        </Card>
      </motion.div>

      {/* Badges */}
      <motion.div
        variants={fadeUp}
        initial="hidden"
        animate="visible"
        transition={{ duration: 0.35, delay: 0.28 }}
      >
        <h2 className="text-xl font-semibold text-white mb-4">Badges &amp; Achievements</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {badges.map((badge) => (
            <Card key={badge.id} className={!badge.unlocked ? "opacity-40" : ""}>
              <CardContent className="p-4 flex flex-col items-center text-center relative">
                {!badge.unlocked && (
                  <div className="absolute top-2 right-2">
                    <Lock className="w-3.5 h-3.5 text-gray-500" />
                  </div>
                )}
                <div className="text-3xl mb-2">{badge.icon}</div>
                <p className="font-semibold text-sm text-white leading-snug">{badge.name}</p>
                <p className="text-[11px] text-gray-400 mt-1 leading-snug">{badge.description}</p>
                {badge.unlocked && (
                  <p className="text-[10px] text-emerald-400 mt-1.5">
                    {badge.unlockedAt ? `Unlocked ${relativeTime(badge.unlockedAt)}` : "Unlocked"}
                  </p>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      </motion.div>

      {/* Recent Activity */}
      {recentActivity.length > 0 && (
        <motion.div
          variants={fadeUp}
          initial="hidden"
          animate="visible"
          transition={{ duration: 0.35, delay: 0.35 }}
        >
          <h2 className="text-xl font-semibold text-white mb-4">Recent Activity</h2>
          <Card>
            <CardContent className="p-6">
              <div className="space-y-4">
                {recentActivity.map((item, i) => (
                  <div key={i} className="flex items-start gap-3">
                    <div className="mt-1.5 w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-white font-medium truncate">{item.lessonTitle}</p>
                      <div className="flex items-center gap-2 mt-0.5">
                        <Badge variant="default" size="sm" className="text-[10px] max-w-[140px] truncate">
                          {item.cohortName}
                        </Badge>
                        <span className="text-xs text-gray-500">{relativeTime(item.completedAt)}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {enrollments.length === 0 && recentActivity.length === 0 && (
        <Card>
          <CardContent className="p-10 text-center">
            <p className="text-4xl mb-3">📚</p>
            <p className="text-white font-semibold mb-1">No activity yet</p>
            <p className="text-gray-400 text-sm mb-5">Enroll in a course to start tracking your progress here.</p>
            <Link to="/#cohorts">
              <Button size="sm">Explore Courses</Button>
            </Link>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Settings({
  profile,
  onSaved,
}: {
  profile: ProfileData;
  onSaved: (updated: ProfileData["user"]) => void;
}) {
  const [form, setForm] = useState({
    name: profile.user.name,
    phone: profile.user.phone,
    location: profile.user.location,
    bio: profile.user.bio,
    linkedinUrl: profile.user.linkedinUrl,
    githubUrl: profile.user.githubUrl,
    websiteUrl: profile.user.websiteUrl,
  });
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setSaveError(null);
    setSaveSuccess(false);
    try {
      const result = await api.updateProfile(form);
      onSaved(result.user);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : "Failed to save");
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      {/* Avatar */}
      <Card>
        <CardContent className="p-6">
          <h3 className="text-base font-semibold text-white mb-4">Avatar</h3>
          <div className="flex items-center gap-5">
            {profile.user.avatar ? (
              <img
                src={profile.user.avatar}
                alt={profile.user.name}
                className="w-16 h-16 rounded-full object-cover ring-4 ring-gray-700"
              />
            ) : (
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-emerald-600 to-blue-600 flex items-center justify-center ring-4 ring-gray-700">
                <span className="text-xl font-bold text-white">
                  {profile.user.name.charAt(0).toUpperCase()}
                </span>
              </div>
            )}
            <div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="gap-2 opacity-50 cursor-not-allowed"
                disabled
              >
                <Camera className="w-4 h-4" />
                Upload Photo (Coming Soon)
              </Button>
              <p className="text-xs text-gray-500 mt-2">Avatar upload will be available soon</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Personal Info */}
      <Card>
        <CardContent className="p-6">
          <h3 className="text-base font-semibold text-white mb-4">Personal Info</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Full Name"
              name="name"
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="Your name"
              required
            />
            <div>
              <label className="block text-sm font-medium text-foreground mb-1.5">Email</label>
              <div className="flex items-center gap-3 px-4 py-3 rounded-xl bg-surface-2 border border-border opacity-50">
                <Mail className="w-4 h-4 text-muted shrink-0" />
                <span className="text-sm text-foreground truncate">{profile.user.email}</span>
              </div>
              <p className="mt-1 text-xs text-muted">Email cannot be changed</p>
            </div>
            <Input
              label="Phone"
              name="phone"
              value={form.phone}
              onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
              placeholder="+91 98765 43210"
            />
            <Input
              label="Location"
              name="location"
              value={form.location}
              onChange={(e) => setForm((f) => ({ ...f, location: e.target.value }))}
              placeholder="City, Country"
            />
          </div>
        </CardContent>
      </Card>

      {/* Bio */}
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-white">Bio</h3>
            <span className="text-xs text-gray-500">{form.bio.length}/200</span>
          </div>
          <textarea
            value={form.bio}
            onChange={(e) => setForm((f) => ({ ...f, bio: e.target.value.slice(0, 200) }))}
            placeholder="Tell others about yourself..."
            rows={3}
            className="w-full px-4 py-3 rounded-xl bg-surface-2 border border-border text-foreground text-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary/50 placeholder:text-muted"
          />
        </CardContent>
      </Card>

      {/* Social Links */}
      <Card>
        <CardContent className="p-6">
          <h3 className="text-base font-semibold text-white mb-4">Social Links</h3>
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-blue-600/20 flex items-center justify-center shrink-0">
                <LinkedinIcon className="w-4 h-4 text-blue-400" />
              </div>
              <Input
                name="linkedin"
                value={form.linkedinUrl}
                onChange={(e) => setForm((f) => ({ ...f, linkedinUrl: e.target.value }))}
                placeholder="https://linkedin.com/in/username"
                className="flex-1"
              />
            </div>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-gray-700 flex items-center justify-center shrink-0">
                <GithubIcon className="w-4 h-4 text-gray-300" />
              </div>
              <Input
                name="github"
                value={form.githubUrl}
                onChange={(e) => setForm((f) => ({ ...f, githubUrl: e.target.value }))}
                placeholder="https://github.com/username"
                className="flex-1"
              />
            </div>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-emerald-600/20 flex items-center justify-center shrink-0">
                <Globe className="w-4 h-4 text-emerald-400" />
              </div>
              <Input
                name="website"
                value={form.websiteUrl}
                onChange={(e) => setForm((f) => ({ ...f, websiteUrl: e.target.value }))}
                placeholder="https://yourwebsite.com"
                className="flex-1"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Save */}
      <div className="flex items-center gap-4">
        <Button type="submit" loading={isSaving}>
          {isSaving ? "Saving..." : "Save Changes"}
        </Button>
        <AnimatePresence>
          {saveSuccess && (
            <motion.span
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0 }}
              className="flex items-center gap-1.5 text-sm text-emerald-400"
            >
              <Check className="w-4 h-4" />
              Saved!
            </motion.span>
          )}
          {saveError && (
            <motion.span
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-sm text-red-400"
            >
              {saveError}
            </motion.span>
          )}
        </AnimatePresence>
      </div>
    </form>
  );
}


export function meta() {
  return [
    { title: "Profile | AlgoUniversity" },
    { name: "description", content: "Your learning profile and progress." },
  ];
}

export default function Profile() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "settings">("overview");

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate("/signin?redirect=/profile");
    }
  }, [authLoading, isAuthenticated, navigate]);

  useEffect(() => {
    if (!isAuthenticated) return;
    api
      .fetchProfile()
      .then(setProfile)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load profile"))
      .finally(() => setIsLoading(false));
  }, [isAuthenticated]);

  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!isAuthenticated) return null;

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="bg-surface-1 border-b border-border sticky top-0 z-10">
        <Container>
          <div className="py-4 flex items-center justify-between">
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8" />
            </Link>
            <Link to="/dashboard">
              <Button variant="ghost" size="sm" className="gap-2">
                <ArrowLeft className="w-4 h-4" />
                Dashboard
              </Button>
            </Link>
          </div>
        </Container>
      </div>

      <Container className="py-8">
        {/* Tab Bar */}
        <div className="flex gap-1 mb-8 bg-surface-2 rounded-xl p-1 w-fit border border-border">
          {(["overview", "settings"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-5 py-2 rounded-lg text-sm font-medium capitalize transition-all ${
                activeTab === tab
                  ? "bg-surface-3 text-white shadow-sm"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Content */}
        {isLoading ? (
          <div className="space-y-8">
            <Skeleton className="h-44 w-full" />
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-28" />
              ))}
            </div>
            <Skeleton className="h-56 w-full" />
            <Skeleton className="h-40 w-full" />
          </div>
        ) : error ? (
          <Card>
            <CardContent className="p-12 text-center">
              <p className="text-4xl mb-4">⚠️</p>
              <p className="text-white font-semibold mb-2">Couldn't load your profile</p>
              <p className="text-gray-400 text-sm mb-6">{error}</p>
              <Button onClick={() => window.location.reload()}>Try Again</Button>
            </CardContent>
          </Card>
        ) : profile ? (
          <AnimatePresence mode="wait">
            {activeTab === "overview" ? (
              <motion.div
                key="overview"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Overview profile={profile} onEditProfile={() => setActiveTab("settings")} />
              </motion.div>
            ) : (
              <motion.div
                key="settings"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Settings
                  profile={profile}
                  onSaved={(updated) => setProfile((p) => (p ? { ...p, user: updated } : p))}
                />
              </motion.div>
            )}
          </AnimatePresence>
        ) : null}
      </Container>
    </div>
  );
}
