// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  Clock,
  Code2,
  History,
  Loader2,
  Lock,
  Play,
  RotateCcw,
  Send,
  XCircle,
} from "lucide-react";
import { useAuth } from "~/lib/auth";
import {
  api,
  type JudgeRunResult,
  type ProblemDetail,
  type ProblemLanguage,
  type ProblemSubmission,
} from "~/lib/api";
import { CohortPageNav } from "~/components/CohortPageNav";
import { Markdown } from "~/components/ctf/Markdown";
import {
  DifficultyBadge,
  SolveStatusIcon,
  VerdictBadge,
} from "~/components/problems/Badges";
import {
  formatRuntimeMs,
  formatSubmissionTime,
  LANGUAGE_LABELS,
} from "~/lib/problems";

export function meta() {
  return [{ title: "Solve Problem — AlgoUniversity" }];
}

type LeftTab = "description" | "editorial" | "submissions";

export default function ProblemWorkspacePage() {
  const { slug, problemSlug } = useParams<{ slug: string; problemSlug: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [cohortName, setCohortName] = useState("");
  const [problem, setProblem] = useState<ProblemDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [leftTab, setLeftTab] = useState<LeftTab>("description");
  const [language, setLanguage] = useState<ProblemLanguage>("python");
  const [code, setCode] = useState("");

  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [result, setResult] = useState<JudgeRunResult | null>(null);
  const [lastSubmitMeta, setLastSubmitMeta] = useState<{
    firstSolve?: boolean;
    pointsAwarded?: number;
  } | null>(null);

  const [submissions, setSubmissions] = useState<ProblemSubmission[]>([]);
  const [loadingSubs, setLoadingSubs] = useState(false);
  const [selectedSubmission, setSelectedSubmission] = useState<ProblemSubmission | null>(null);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/problems/${problemSlug}`);
    }
  }, [authLoading, isAuthenticated, navigate, slug, problemSlug]);

  const loadProblem = useCallback(async () => {
    if (!slug || !problemSlug) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.getProblemDetail(slug, problemSlug);
      setCohortName(res.cohort.name);
      setProblem(res.problem);
      const defaultLang = (res.problem.availableLanguages?.[0] ?? "python") as ProblemLanguage;
      setLanguage(defaultLang);
      setCode(res.problem.starterCode?.[defaultLang] ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load problem.");
    } finally {
      setLoading(false);
    }
  }, [slug, problemSlug]);

  const loadSubmissions = useCallback(async () => {
    if (!slug || !problemSlug) return;
    setLoadingSubs(true);
    try {
      const res = await api.getProblemSubmissions(slug, problemSlug);
      setSubmissions(res.submissions);
    } catch {
      setSubmissions([]);
    } finally {
      setLoadingSubs(false);
    }
  }, [slug, problemSlug]);

  useEffect(() => {
    if (isAuthenticated) loadProblem();
  }, [isAuthenticated, loadProblem]);

  useEffect(() => {
    if (isAuthenticated && leftTab === "submissions") {
      loadSubmissions();
    }
  }, [isAuthenticated, leftTab, loadSubmissions]);

  const handleLanguageChange = (nextLang: ProblemLanguage) => {
    setLanguage(nextLang);
    if (problem?.starterCode?.[nextLang]) {
      setCode(problem.starterCode[nextLang]);
    }
  };

  const handleReset = () => {
    if (problem?.starterCode?.[language]) {
      setCode(problem.starterCode[language]);
    }
  };

  const handleEditorKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const target = e.currentTarget;
      const start = target.selectionStart;
      const end = target.selectionEnd;
      const next = code.slice(0, start) + "    " + code.slice(end);
      setCode(next);
      requestAnimationFrame(() => {
        target.selectionStart = target.selectionEnd = start + 4;
      });
    }
  };

  const handleRun = async () => {
    if (!slug || !problemSlug || running || submitting) return;
    setRunning(true);
    setActionError(null);
    setLastSubmitMeta(null);
    try {
      const res = await api.runProblemCode(slug, problemSlug, code, language);
      setResult(res);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to run code.");
    } finally {
      setRunning(false);
    }
  };

  const handleSubmit = async () => {
    if (!slug || !problemSlug || running || submitting) return;
    setSubmitting(true);
    setActionError(null);
    setLastSubmitMeta(null);
    try {
      const { submission } = await api.submitProblemCode(slug, problemSlug, code, language);
      setResult({
        verdict: submission.verdict,
        passedTests: submission.passedTests,
        totalTests: submission.totalTests,
        executionTimeMs: submission.executionTimeMs ?? 0,
        errorMessage: submission.errorMessage,
        testResults: submission.testResults,
      });
      setLastSubmitMeta({
        firstSolve: submission.firstSolve,
        pointsAwarded: submission.pointsAwarded,
      });
      // Refresh problem if newly accepted (unlocks editorial & updates status)
      if (submission.verdict === "AC") {
        const refreshed = await api.getProblemDetail(slug, problemSlug);
        setProblem(refreshed.problem);
      } else if (problem && problem.status === "unsolved") {
        setProblem({ ...problem, status: "attempted" });
      }
      if (leftTab === "submissions") {
        loadSubmissions();
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to submit solution.");
    } finally {
      setSubmitting(false);
    }
  };

  if (authLoading || loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error || !problem) {
    return (
      <div className="min-h-screen bg-background">
        <CohortPageNav slug={slug!} cohortName={cohortName} activeTab="problems" />
        <div className="max-w-2xl mx-auto px-4 py-16 text-center">
          <p className="text-rose-400 font-medium mb-4">{error ?? "Problem not found."}</p>
          <Link
            to={`/cohort/${slug}/problems`}
            className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Coding Problems
          </Link>
        </div>
      </div>
    );
  }

  const languages = (problem.availableLanguages?.length
    ? problem.availableLanguages
    : ["python"]) as ProblemLanguage[];

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <CohortPageNav slug={slug!} cohortName={cohortName} activeTab="problems" />

      <div className="flex-1 max-w-[1600px] w-full mx-auto px-4 sm:px-6 py-4 flex flex-col gap-4">
        {/* Top bar */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              to={`/cohort/${slug}/problems`}
              className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-foreground transition-colors shrink-0"
            >
              <ArrowLeft className="w-4 h-4" />
              Problems
            </Link>
            <span className="text-border">/</span>
            <SolveStatusIcon status={problem.status} />
            <h1 className="text-lg sm:text-xl font-bold text-foreground truncate">
              {problem.title}
            </h1>
            <DifficultyBadge difficulty={problem.difficulty} />
          </div>

          <div className="flex items-center gap-3 text-xs text-muted">
            <span className="inline-flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" />
              {problem.timeLimitMs} ms
            </span>
            <span className="font-semibold text-foreground">+{problem.points} pts</span>
          </div>
        </div>

        {/* Split workspace */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 flex-1 min-h-[600px]">
          {/* Left Panel: Description / Editorial / Submissions */}
          <section className="rounded-xl border border-border bg-surface-1 flex flex-col overflow-hidden">
            <div className="flex items-center border-b border-border bg-surface-2/40 px-2">
              {(
                [
                  { id: "description", label: "Description", icon: Code2 },
                  { id: "editorial", label: "Editorial", icon: BookOpen },
                  { id: "submissions", label: "Submissions", icon: History },
                ] as const
              ).map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setLeftTab(id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                    leftTab === id
                      ? "border-primary text-foreground"
                      : "border-transparent text-muted hover:text-foreground"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {label}
                  {id === "editorial" && problem.editorialLocked && (
                    <Lock className="w-3 h-3 text-muted" />
                  )}
                </button>
              ))}
            </div>

            <div className="p-5 overflow-y-auto flex-1 space-y-5">
              {leftTab === "description" && (
                <>
                  {/* Tags */}
                  {problem.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {problem.tags.map((t) => (
                        <span
                          key={t}
                          className="px-2 py-0.5 rounded-full bg-surface-3 text-xs text-muted"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}

                  <Markdown text={problem.statement} />

                  {problem.inputFormat && (
                    <div>
                      <h2 className="text-sm font-semibold text-foreground mb-2">Input Format</h2>
                      <Markdown text={problem.inputFormat} />
                    </div>
                  )}

                  {problem.outputFormat && (
                    <div>
                      <h2 className="text-sm font-semibold text-foreground mb-2">Output Format</h2>
                      <Markdown text={problem.outputFormat} />
                    </div>
                  )}

                  {problem.constraints && (
                    <div>
                      <h2 className="text-sm font-semibold text-foreground mb-2">Constraints</h2>
                      <Markdown text={problem.constraints} />
                    </div>
                  )}

                  {/* Sample Test Cases */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h2 className="text-sm font-semibold text-foreground">Sample Test Cases</h2>
                      {problem.hiddenTestCount > 0 && (
                        <span className="text-xs text-muted">
                          + {problem.hiddenTestCount} hidden test
                          {problem.hiddenTestCount === 1 ? "" : "s"}
                        </span>
                      )}
                    </div>
                    {problem.sampleTests.map((tc, i) => (
                      <div
                        key={tc.id}
                        className="rounded-lg border border-border bg-surface-2/60 p-3.5 space-y-2"
                      >
                        <p className="text-xs font-semibold text-muted uppercase tracking-wider">
                          Example {i + 1}
                        </p>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          <div>
                            <p className="text-[11px] text-muted mb-1">Input</p>
                            <pre className="p-2 rounded bg-surface-3 text-xs font-mono text-foreground overflow-x-auto whitespace-pre-wrap">
                              {tc.input || "(empty)"}
                            </pre>
                          </div>
                          <div>
                            <p className="text-[11px] text-muted mb-1">Expected Output</p>
                            <pre className="p-2 rounded bg-surface-3 text-xs font-mono text-foreground overflow-x-auto whitespace-pre-wrap">
                              {tc.expectedOutput}
                            </pre>
                          </div>
                        </div>
                        {tc.explanation && (
                          <p className="text-xs text-muted">{tc.explanation}</p>
                        )}
                      </div>
                    ))}
                  </div>
                </>
              )}

              {leftTab === "editorial" && (
                <div>
                  {problem.editorialLocked ? (
                    <div className="py-12 text-center">
                      <Lock className="w-8 h-8 text-muted mx-auto mb-3 opacity-60" />
                      <h2 className="text-base font-semibold text-foreground mb-1">
                        Editorial Locked
                      </h2>
                      <p className="text-sm text-muted max-w-sm mx-auto">
                        Get an Accepted (AC) submission on this problem to unlock the editorial and reference solution.
                      </p>
                    </div>
                  ) : problem.editorial ? (
                    <Markdown text={problem.editorial} />
                  ) : (
                    <p className="text-sm text-muted py-8 text-center">
                      No editorial has been published for this problem yet.
                    </p>
                  )}
                </div>
              )}

              {leftTab === "submissions" && (
                <div className="space-y-3">
                  {loadingSubs ? (
                    <div className="py-10 flex justify-center">
                      <Loader2 className="w-5 h-5 animate-spin text-primary" />
                    </div>
                  ) : submissions.length === 0 ? (
                    <div className="py-12 text-center">
                      <History className="w-8 h-8 text-muted mx-auto mb-3 opacity-60" />
                      <p className="text-sm text-muted">
                        No submissions yet. Submit your solution to see history here.
                      </p>
                    </div>
                  ) : (
                    <>
                      <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse text-xs">
                          <thead>
                            <tr className="border-b border-border text-muted uppercase tracking-wider">
                              <th className="py-2 pr-3">Verdict</th>
                              <th className="py-2 px-3">Language</th>
                              <th className="py-2 px-3 text-right">Tests</th>
                              <th className="py-2 px-3 text-right">Runtime</th>
                              <th className="py-2 pl-3 text-right">When</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border">
                            {submissions.map((sub) => (
                              <tr
                                key={sub.id}
                                onClick={() =>
                                  setSelectedSubmission(
                                    selectedSubmission?.id === sub.id ? null : sub
                                  )
                                }
                                className={`cursor-pointer hover:bg-surface-2/60 transition-colors ${
                                  selectedSubmission?.id === sub.id ? "bg-surface-2" : ""
                                }`}
                              >
                                <td className="py-2.5 pr-3">
                                  <VerdictBadge verdict={sub.verdict} compact />
                                </td>
                                <td className="py-2.5 px-3 text-foreground">
                                  {LANGUAGE_LABELS[sub.language] ?? sub.language}
                                </td>
                                <td className="py-2.5 px-3 text-right tabular-nums text-muted">
                                  {sub.passedTests}/{sub.totalTests}
                                </td>
                                <td className="py-2.5 px-3 text-right tabular-nums text-muted">
                                  {formatRuntimeMs(sub.executionTimeMs)}
                                </td>
                                <td className="py-2.5 pl-3 text-right text-muted whitespace-nowrap">
                                  {formatSubmissionTime(sub.createdAt)}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      {selectedSubmission && (
                        <div className="rounded-lg border border-border bg-surface-2/60 p-3 space-y-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-foreground">
                              Submission #{selectedSubmission.id} ({LANGUAGE_LABELS[selectedSubmission.language]})
                            </span>
                            {selectedSubmission.code && (
                              <button
                                type="button"
                                onClick={() => {
                                  setLanguage(selectedSubmission.language);
                                  setCode(selectedSubmission.code || "");
                                }}
                                className="text-xs text-primary hover:underline font-medium"
                              >
                                Load into editor
                              </button>
                            )}
                          </div>
                          {selectedSubmission.errorMessage && (
                            <pre className="p-2 rounded bg-rose-500/10 border border-rose-500/20 text-xs font-mono text-rose-300 overflow-x-auto whitespace-pre-wrap">
                              {selectedSubmission.errorMessage}
                            </pre>
                          )}
                          {selectedSubmission.code && (
                            <pre className="p-2.5 rounded bg-surface-3 text-xs font-mono text-foreground overflow-x-auto max-h-60">
                              {selectedSubmission.code}
                            </pre>
                          )}
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          </section>

          {/* Right Panel: Editor + Console */}
          <section className="flex flex-col gap-4">
            <div className="rounded-xl border border-border bg-surface-1 flex flex-col flex-1 overflow-hidden min-h-[380px]">
              {/* Editor toolbar */}
              <div className="flex items-center justify-between gap-2 px-3 py-2 border-b border-border bg-surface-2/40">
                <select
                  value={language}
                  onChange={(e) => handleLanguageChange(e.target.value as ProblemLanguage)}
                  aria-label="Select programming language"
                  className="px-2.5 py-1.5 rounded-lg bg-surface-2 border border-border text-xs font-medium text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                >
                  {languages.map((lang) => (
                    <option key={lang} value={lang}>
                      {LANGUAGE_LABELS[lang] ?? lang}
                    </option>
                  ))}
                </select>

                <button
                  type="button"
                  onClick={handleReset}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Reset
                </button>
              </div>

              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onKeyDown={handleEditorKeyDown}
                spellCheck={false}
                autoCapitalize="off"
                autoComplete="off"
                autoCorrect="off"
                aria-label="Code editor"
                placeholder="Write your solution here..."
                className="flex-1 w-full p-4 bg-background text-foreground font-mono text-sm leading-6 resize-none focus:outline-none min-h-[280px]"
              />

              {/* Action buttons */}
              <div className="flex items-center justify-between gap-3 px-4 py-3 border-t border-border bg-surface-2/40">
                <span className="text-xs text-muted hidden sm:inline">
                  Tab inserts 4 spaces
                </span>
                <div className="flex items-center gap-2 ml-auto">
                  <button
                    type="button"
                    onClick={handleRun}
                    disabled={running || submitting || !code.trim()}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 text-sm font-semibold text-foreground disabled:opacity-50 transition-colors"
                  >
                    {running ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Play className="w-4 h-4" />
                    )}
                    Run Samples
                  </button>
                  <button
                    type="button"
                    onClick={handleSubmit}
                    disabled={running || submitting || !code.trim()}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary hover:bg-primary/90 text-sm font-semibold text-white disabled:opacity-50 transition-colors"
                  >
                    {submitting ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Send className="w-4 h-4" />
                    )}
                    Submit
                  </button>
                </div>
              </div>
            </div>

            {/* Output / Verdict console */}
            <div className="rounded-xl border border-border bg-surface-1 p-4 space-y-3 min-h-[160px]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-muted">
                  Verdict &amp; Test Results
                </h2>
                {result && (
                  <div className="flex items-center gap-2.5">
                    <VerdictBadge verdict={result.verdict} />
                    <span className="text-xs text-muted tabular-nums">
                      {result.passedTests}/{result.totalTests} passed
                    </span>
                    <span className="text-xs text-muted tabular-nums">
                      {formatRuntimeMs(result.executionTimeMs)}
                    </span>
                  </div>
                )}
              </div>

              {actionError && (
                <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                  {actionError}
                </div>
              )}

              {lastSubmitMeta?.firstSolve && (
                <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300 font-medium">
                  Problem solved! +{lastSubmitMeta.pointsAwarded} leaderboard points awarded.
                  {problem.editorial ? " Editorial unlocked!" : ""}
                </div>
              )}

              {!result && !actionError && (
                <p className="text-xs text-muted py-4">
                  Click <strong className="text-foreground">Run Samples</strong> to test against sample cases, or{" "}
                  <strong className="text-foreground">Submit</strong> to grade against all sample and hidden tests.
                </p>
              )}

              {result?.errorMessage && (
                <pre className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-xs font-mono text-rose-300 overflow-x-auto whitespace-pre-wrap">
                  {result.errorMessage}
                </pre>
              )}

              {result && result.testResults.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {result.testResults.map((tc) => (
                    <div
                      key={tc.index}
                      className={`rounded-lg border p-3 text-xs space-y-1.5 ${
                        tc.passed
                          ? "border-emerald-500/30 bg-emerald-500/5"
                          : "border-rose-500/30 bg-rose-500/5"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 font-semibold text-foreground">
                          {tc.passed ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                          ) : (
                            <XCircle className="w-3.5 h-3.5 text-rose-400" />
                          )}
                          {tc.isSample ? `Sample #${tc.index}` : `Hidden #${tc.index}`}
                        </span>
                        <span className="text-[11px] text-muted tabular-nums">
                          {tc.verdict} · {formatRuntimeMs(tc.timeMs)}
                        </span>
                      </div>

                      {tc.isSample && !tc.passed && (
                        <div className="space-y-1 pt-1">
                          {tc.expectedOutput !== undefined && (
                            <div>
                              <span className="text-muted">Expected: </span>
                              <code className="font-mono text-foreground">{tc.expectedOutput}</code>
                            </div>
                          )}
                          {tc.actualOutput !== undefined && (
                            <div>
                              <span className="text-muted">Got: </span>
                              <code className="font-mono text-rose-300">
                                {tc.actualOutput || "(empty)"}
                              </code>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
