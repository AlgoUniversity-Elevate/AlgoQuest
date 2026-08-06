import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type Cohort, type CurriculumModule, type CurriculumAssignment, type AssignmentSubmission } from "~/lib/api";
import { Container, Section, Card, CardContent } from "~/components/ui";
import { StickyHeader } from "~/components/vsl";
import { ArrowLeft, Plus, Edit2, CheckCircle, Clock, ChevronRight, FileText, Download, Users } from "lucide-react";
import { format } from "date-fns";

export function meta() {
  return [
    { title: "Mentor Dashboard - AlgoUniversity" },
  ];
}

export default function MentorDashboard() {
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [selectedCohortSlug, setSelectedCohortSlug] = useState<string>("");
  const [modules, setModules] = useState<CurriculumModule[]>([]);
  const [selectedModuleId, setSelectedModuleId] = useState<number | null>(null);
  
  const [assignments, setAssignments] = useState<CurriculumAssignment[]>([]);
  
  // Create / Edit mode
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingAssignment, setEditingAssignment] = useState<CurriculumAssignment | null>(null);
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    due_date: "",
    allow_late_submission: false,
    max_marks: 10,
    published_at: "",
  });
  const [fileToUpload, setFileToUpload] = useState<File | null>(null);

  // Submissions view
  const [viewingAssignment, setViewingAssignment] = useState<CurriculumAssignment | null>(null);
  const [submissions, setSubmissions] = useState<AssignmentSubmission[]>([]);
  const [gradingSubmission, setGradingSubmission] = useState<AssignmentSubmission | null>(null);
  const [gradeData, setGradeData] = useState({ obtained_marks: 0, feedback: "" });

  useEffect(() => {
    if (!authLoading && (!isAuthenticated || !user?.isStaff)) {
      navigate("/");
    }
  }, [authLoading, isAuthenticated, user, navigate]);

  useEffect(() => {
    if (user?.isStaff) {
      api.getCohorts().then(res => setCohorts(res.cohorts)).catch(console.error);
    }
  }, [user]);

  useEffect(() => {
    if (selectedCohortSlug) {
      api.getCohortCurriculum(selectedCohortSlug).then(res => {
        setModules(res.modules);
        setSelectedModuleId(null);
        setAssignments([]);
      }).catch(console.error);
    }
  }, [selectedCohortSlug]);

  useEffect(() => {
    if (selectedCohortSlug && selectedModuleId) {
      loadAssignments();
    }
  }, [selectedCohortSlug, selectedModuleId]);

  const loadAssignments = async () => {
    if (!selectedCohortSlug || !selectedModuleId) return;
    try {
      const res = await api.getMentorModuleAssignments(selectedCohortSlug, selectedModuleId);
      setAssignments(res.assignments);
    } catch (e) {
      console.error(e);
    }
  };

  const loadSubmissions = async (assignment: CurriculumAssignment) => {
    if (!selectedCohortSlug) return;
    try {
      const res = await api.getMentorAssignmentSubmissions(selectedCohortSlug, assignment.id);
      setSubmissions(res.submissions);
      setViewingAssignment(assignment);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSaveAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCohortSlug || !selectedModuleId) return;
    
    const form = new FormData();
    form.append("title", formData.title);
    form.append("description", formData.description);
    form.append("dueDate", new Date(formData.due_date).toISOString());
    form.append("allowLateSubmission", String(formData.allow_late_submission));
    form.append("maxMarks", String(formData.max_marks));
    if (formData.published_at) {
      form.append("publishedAt", new Date(formData.published_at).toISOString());
    } else {
      // draft
      form.append("publishedAt", "");
    }
    
    if (fileToUpload) {
      form.append("attachment", fileToUpload);
    }

    try {
      if (editingAssignment) {
        await api.updateMentorAssignment(selectedCohortSlug, editingAssignment.id, form);
      } else {
        await api.createMentorAssignment(selectedCohortSlug, selectedModuleId, form);
      }
      setIsFormOpen(false);
      setEditingAssignment(null);
      setFileToUpload(null);
      loadAssignments();
    } catch (err) {
      console.error(err);
      alert("Failed to save assignment.");
    }
  };

  const handleGradeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCohortSlug || !gradingSubmission || !viewingAssignment) return;
    
    try {
      await api.gradeMentorSubmission(selectedCohortSlug, gradingSubmission.id, gradeData);
      setGradingSubmission(null);
      loadSubmissions(viewingAssignment); // refresh submissions
    } catch (err) {
      console.error(err);
      alert("Failed to submit grade.");
    }
  };

  const openEditForm = (a: CurriculumAssignment) => {
    setEditingAssignment(a);
    const tzoffset = (new Date()).getTimezoneOffset() * 60000;
    const toDatetimeLocal = (isoStr: string) => {
      if (!isoStr) return "";
      return new Date(new Date(isoStr).getTime() - tzoffset).toISOString().slice(0, 16);
    };
    
    setFormData({
      title: a.title,
      description: a.description,
      due_date: toDatetimeLocal(a.dueDate),
      allow_late_submission: a.allowLateSubmission,
      max_marks: a.maxMarks,
      published_at: a.publishedAt ? toDatetimeLocal(a.publishedAt) : "",
    });
    setIsFormOpen(true);
  };

  if (authLoading || !user?.isStaff) return null;

  return (
    <div className="min-h-screen bg-background">
      <StickyHeader alwaysVisible />
      <Section padding="lg" className="pt-16">
        <Container>
          <div className="mb-8 flex items-center justify-between">
            <div>
              <Link to="/dashboard" className="inline-flex items-center gap-2 text-sm text-muted hover:text-foreground transition-colors mb-4">
                <ArrowLeft className="w-4 h-4" />
                Back to Dashboard
              </Link>
              <h1 className="text-3xl font-bold text-foreground flex items-center gap-3">
                <Users className="w-8 h-8 text-primary" />
                Mentor Dashboard
              </h1>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Sidebar Controls */}
            <div className="lg:col-span-1 space-y-6">
              <div>
                <label className="block text-sm font-medium text-foreground mb-2">Select Cohort</label>
                <select
                  value={selectedCohortSlug}
                  onChange={(e) => setSelectedCohortSlug(e.target.value)}
                  className="w-full rounded-lg bg-surface-2 border border-border px-4 py-2.5 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                >
                  <option value="">-- Choose a Cohort --</option>
                  {cohorts.map(c => (
                    <option key={c.slug} value={c.slug}>{c.name}</option>
                  ))}
                </select>
              </div>

              {selectedCohortSlug && modules.length > 0 && (
                <div>
                  <label className="block text-sm font-medium text-foreground mb-2">Select Module</label>
                  <select
                    value={selectedModuleId || ""}
                    onChange={(e) => {
                      setSelectedModuleId(Number(e.target.value));
                      setViewingAssignment(null);
                      setIsFormOpen(false);
                    }}
                    className="w-full rounded-lg bg-surface-2 border border-border px-4 py-2.5 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                  >
                    <option value="">-- Choose a Module --</option>
                    {modules.map(m => (
                      <option key={m.id} value={m.id}>{m.title}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {/* Main Content Area */}
            <div className="lg:col-span-3">
              {!selectedModuleId ? (
                <div className="text-center py-24 bg-surface-1 border border-border rounded-xl">
                  <h3 className="text-lg font-semibold text-foreground">Select a module to manage assignments</h3>
                </div>
              ) : viewingAssignment ? (
                // Submissions View
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <button onClick={() => setViewingAssignment(null)} className="flex items-center gap-2 text-sm text-muted hover:text-foreground">
                      <ArrowLeft className="w-4 h-4" />
                      Back to Assignments
                    </button>
                    <h2 className="text-xl font-bold">{viewingAssignment.title} - Submissions</h2>
                  </div>
                  
                  {gradingSubmission ? (
                    <Card className="border-primary">
                      <CardContent className="p-6">
                        <h3 className="text-lg font-bold mb-4">Grade Submission: {gradingSubmission.studentName}</h3>
                        <div className="mb-6 p-4 bg-surface-2 rounded-lg text-sm whitespace-pre-wrap">
                          {gradingSubmission.latestAttempt?.textAnswer || "No text provided"}
                        </div>
                        {gradingSubmission.latestAttempt?.fileUploadUrl && (
                          <div className="mb-6">
                            <a href={gradingSubmission.latestAttempt.fileUploadUrl} target="_blank" rel="noreferrer" className="flex items-center gap-2 text-primary hover:underline">
                              <Download className="w-4 h-4" /> View Attachment
                            </a>
                          </div>
                        )}
                        <form onSubmit={handleGradeSubmit} className="space-y-4">
                          <div>
                            <label className="block text-sm mb-1">Marks (Out of {viewingAssignment.maxMarks})</label>
                            <input
                              type="number"
                              step="0.1"
                              required
                              value={gradeData.obtained_marks}
                              onChange={(e) => setGradeData({ ...gradeData, obtained_marks: parseFloat(e.target.value) })}
                              className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground"
                            />
                          </div>
                          <div>
                            <label className="block text-sm mb-1">Feedback</label>
                            <textarea
                              required
                              value={gradeData.feedback}
                              onChange={(e) => setGradeData({ ...gradeData, feedback: e.target.value })}
                              className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground min-h-[100px]"
                            />
                          </div>
                          <div className="flex gap-2">
                            <button type="button" onClick={() => setGradingSubmission(null)} className="px-4 py-2 rounded-lg border border-border hover:bg-surface-2 text-sm">Cancel</button>
                            <button type="submit" className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium">Save Grade</button>
                          </div>
                        </form>
                      </CardContent>
                    </Card>
                  ) : submissions.length === 0 ? (
                    <div className="text-center py-12 bg-surface-1 border border-border rounded-xl">
                      No submissions yet.
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {submissions.map(sub => (
                        <Card key={sub.id}>
                          <CardContent className="p-4 flex items-center justify-between">
                            <div>
                              <p className="font-semibold">{sub.studentName} <span className="text-sm font-normal text-muted">({sub.studentEmail})</span></p>
                              <div className="text-sm mt-1 flex gap-4">
                                <span>Status: {sub.status}</span>
                                {sub.gradedAt && <span className="text-green-500">Marks: {sub.obtainedMarks}</span>}
                              </div>
                            </div>
                            <button
                              onClick={() => {
                                setGradingSubmission(sub);
                                setGradeData({
                                  obtained_marks: sub.obtainedMarks || 0,
                                  feedback: sub.feedback || ""
                                });
                              }}
                              className="px-4 py-2 bg-primary/10 text-primary rounded-lg text-sm font-medium hover:bg-primary/20"
                            >
                              {sub.gradedAt ? "Edit Grade" : "Grade"}
                            </button>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}
                </div>
              ) : isFormOpen ? (
                // Form View
                <Card>
                  <CardContent className="p-6">
                    <h2 className="text-xl font-bold mb-6">{editingAssignment ? "Edit Assignment" : "New Assignment"}</h2>
                    <form onSubmit={handleSaveAssignment} className="space-y-4">
                      <div>
                        <label className="block text-sm mb-1">Title</label>
                        <input type="text" required value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                      </div>
                      <div>
                        <label className="block text-sm mb-1">Instructions / Description</label>
                        <textarea required value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground min-h-[100px]" />
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-sm mb-1">Due Date</label>
                          <input type="datetime-local" required value={formData.due_date} onChange={e => setFormData({...formData, due_date: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                        <div>
                          <label className="block text-sm mb-1">Published At (Leave empty for Draft)</label>
                          <input type="datetime-local" value={formData.published_at} onChange={e => setFormData({...formData, published_at: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-sm mb-1">Max Marks</label>
                          <input type="number" required value={formData.max_marks} onChange={e => setFormData({...formData, max_marks: parseFloat(e.target.value)})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                        <div className="flex items-center mt-6">
                          <input type="checkbox" id="allowLate" checked={formData.allow_late_submission} onChange={e => setFormData({...formData, allow_late_submission: e.target.checked})} className="mr-2" />
                          <label htmlFor="allowLate" className="text-sm">Allow Late Submissions</label>
                        </div>
                      </div>
                      <div>
                        <label className="block text-sm mb-1">Attachment</label>
                        <input type="file" onChange={e => setFileToUpload(e.target.files?.[0] || null)} className="w-full text-sm" />
                      </div>
                      <div className="pt-4 flex gap-3">
                        <button type="button" onClick={() => setIsFormOpen(false)} className="px-4 py-2 rounded-lg border border-border hover:bg-surface-2 text-sm">Cancel</button>
                        <button type="submit" className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium">Save</button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              ) : (
                // Assignments List
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold">Assignments</h2>
                    <button
                      onClick={() => {
                        setEditingAssignment(null);
                        setFormData({ title: "", description: "", due_date: "", allow_late_submission: false, max_marks: 10, published_at: "" });
                        setFileToUpload(null);
                        setIsFormOpen(true);
                      }}
                      className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90"
                    >
                      <Plus className="w-4 h-4" /> New Assignment
                    </button>
                  </div>
                  
                  {assignments.length === 0 ? (
                    <div className="text-center py-12 bg-surface-1 border border-border rounded-xl">
                      <FileText className="w-12 h-12 text-muted mx-auto mb-4" />
                      <h3 className="text-lg font-semibold text-foreground">No assignments</h3>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {assignments.map(a => (
                        <Card key={a.id}>
                          <CardContent className="p-4 flex items-center justify-between">
                            <div>
                              <h3 className="font-semibold text-foreground flex items-center gap-2">
                                {a.title}
                                {!a.publishedAt || new Date(a.publishedAt) > new Date() ? (
                                  <span className="px-2 py-0.5 text-xs bg-yellow-500/20 text-yellow-500 rounded-full">Draft</span>
                                ) : (
                                  <span className="px-2 py-0.5 text-xs bg-green-500/20 text-green-500 rounded-full">Published</span>
                                )}
                              </h3>
                              <p className="text-sm text-muted mt-1">Due: {format(new Date(a.dueDate), "PP p")}</p>
                            </div>
                            <div className="flex gap-2">
                              <button
                                onClick={() => loadSubmissions(a)}
                                className="px-3 py-1.5 bg-surface-2 hover:bg-surface-3 border border-border rounded-lg text-sm"
                              >
                                View Submissions
                              </button>
                              <button
                                onClick={() => openEditForm(a)}
                                className="p-1.5 bg-surface-2 hover:bg-surface-3 border border-border rounded-lg text-muted"
                              >
                                <Edit2 className="w-4 h-4" />
                              </button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </Container>
      </Section>
    </div>
  );
}
