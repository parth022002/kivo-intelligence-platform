"use client";

import { useEffect, useState } from "react";
import {
  BookOpen,
  CalendarClock,
  CheckCircle2,
  Download,
  FileSearch,
  GraduationCap,
  HelpCircle,
  MessageSquare,
  Network,
  Send,
  Sparkles,
  Target,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { useActiveWorkspace } from "@/components/providers";
import { Badge, Button, Card, EmptyState, Input, StatusBadge } from "@/components/ui/primitives";
import { apiRequest, type CitationDto, type SubjectDto } from "@/lib/api-client";

type LearnTab = "overview" | "tutor" | "practice" | "review" | "progress";
type TutorMode = "TUTOR" | "GUIDED" | "WORKED_EXAMPLE" | "DIRECT";

interface TutorMessage {
  role: "user" | "assistant";
  content: string;
  citations?: CitationDto[];
  evidenceStatus?: string;
  responseType?: string;
}

const MODE_LABELS: Record<TutorMode, string> = {
  TUTOR: "Hint-first tutor",
  GUIDED: "Guided explanation",
  WORKED_EXAMPLE: "Worked example",
  DIRECT: "Direct answer",
};

export default function LearnStudioPage() {
  const { activeWorkspaceId } = useActiveWorkspace();
  const [tab, setTab] = useState<LearnTab>("overview");
  const [subjects, setSubjects] = useState<SubjectDto[]>([]);
  const [activeSubject, setActiveSubject] = useState<SubjectDto | null>(null);

  // Subject creation
  const [title, setTitle] = useState("");
  const [goal, setGoal] = useState<"learn_subject" | "prepare_exam" | "understand_course">("learn_subject");
  const [courseCode, setCourseCode] = useState("");
  const [courseMode, setCourseMode] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // Tutor state
  const [tutorMode, setTutorMode] = useState<TutorMode>("TUTOR");
  const [depth, setDepth] = useState<"CONCISE" | "STANDARD" | "DEEP">("STANDARD");
  const [prompt, setPrompt] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [selectedCitation, setSelectedCitation] = useState<CitationDto | null>(null);

  useEffect(() => {
    if (!activeWorkspaceId) {
      setSubjects([]);
      setActiveSubject(null);
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiRequest<{ items: SubjectDto[] }>(
          `/subjects?workspace_id=${encodeURIComponent(activeWorkspaceId)}`
        );
        if (cancelled) return;
        setSubjects(res.items);
        if (res.items.length > 0 && !activeSubject) {
          setActiveSubject(res.items[0]);
        }
      } catch {
        // Leave empty if API is offline
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [activeWorkspaceId]);

  async function handleCreateSubject(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    if (!activeWorkspaceId) {
      setNotice("Please create or select an active workspace on the Workspaces page first.");
      return;
    }
    setNotice(null);
    try {
      const s = await apiRequest<SubjectDto>("/subjects", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: activeWorkspaceId,
          title: title.trim(),
          goal,
          course_code: courseCode.trim() || null,
          university_course_mode: courseMode,
        }),
      });
      setSubjects((prev) => [s, ...prev]);
      setActiveSubject(s);
      setTitle("");
      setCourseCode("");
      setNotice(`Subject "${s.title}" created.`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not create subject.");
    }
  }

  async function handleTutorSend(e: React.FormEvent, directOverride = false) {
    e.preventDefault();
    if (!prompt.trim() || !activeSubject) return;
    const userMsg = prompt.trim();
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setPrompt("");
    setSending(true);
    try {
      const res = await apiRequest<{
        session_id: string;
        text: string;
        citations: CitationDto[];
        evidence_status: string;
        response_type: string;
      }>("/learn/tutor/turn", {
        method: "POST",
        body: JSON.stringify({
          subject_id: activeSubject.id,
          session_id: sessionId,
          mode: tutorMode,
          depth,
          message: userMsg,
          direct_answer_override: directOverride,
        }),
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.text,
          citations: res.citations,
          evidenceStatus: res.evidence_status,
          responseType: res.response_type,
        },
      ]);
      if (res.citations.length > 0) setSelectedCitation(res.citations[0]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err instanceof Error ? err.message : "Tutor request failed.",
          evidenceStatus: "UNVERIFIED",
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  const evidenceInspector = (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <FileSearch className="h-4 w-4 text-[#73d7b5]" aria-hidden="true" />
        <h2 className="text-sm font-semibold">Evidence Inspector</h2>
      </div>
      {!selectedCitation ? (
        <p className="text-xs leading-relaxed text-[var(--kivo-text-muted)]">
          Click any server-issued citation chip (e.g. <code>[S1]</code>) inside a tutor response to inspect
          the exact verified source excerpt and page/slide coordinate.
        </p>
      ) : (
        <div className="kivo-card-alt p-3.5 space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <Badge tone="learn">[{selectedCitation.tag}]</Badge>
            <span className="text-[11px] text-[var(--kivo-text-muted)]">
              {selectedCitation.location_label}
            </span>
          </div>
          <p className="text-xs font-semibold text-[var(--kivo-text)]">
            {selectedCitation.source_title}
          </p>
          <blockquote className="border-l-2 border-[#31b58d] pl-3 text-xs leading-relaxed text-[var(--kivo-text-secondary)]">
            {selectedCitation.excerpt}
          </blockquote>
          <p className="text-[10px] text-[var(--kivo-text-muted)]">
            Segment ID: <code>{selectedCitation.segment_id.slice(0, 8)}…</code>
          </p>
        </div>
      )}
    </div>
  );

  const tabs: Array<{ id: LearnTab; label: string; icon: typeof BookOpen }> = [
    { id: "overview", label: "Subjects & Map", icon: Network },
    { id: "tutor", label: "AI Tutor", icon: MessageSquare },
    { id: "practice", label: "Practice", icon: Target },
    { id: "review", label: "Due Review", icon: CalendarClock },
    { id: "progress", label: "Progress", icon: GraduationCap },
  ];

  return (
    <AppShell
      title="Kivo Learn Studio"
      subtitle="Release 1 · Source-grounded tutoring, editable topic maps, validated practice & spaced review"
      rightPanel={evidenceInspector}
    >
      <div className="space-y-6">
        {/* Studio Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-[var(--kivo-border)] pb-3" role="tablist">
          {tabs.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                role="tab"
                aria-selected={active}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-2 rounded-[10px] px-3.5 py-2 text-sm font-medium transition-colors cursor-pointer ${
                  active
                    ? "bg-[#153d33] text-[#73d7b5] border border-[#31b58d]/50"
                    : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                {t.label}
              </button>
            );
          })}
        </div>

        {/* OVERVIEW / SUBJECTS */}
        {tab === "overview" && (
          <div className="space-y-6">
            <Card className="p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold">Create a subject workspace</h2>
                  <p className="mt-1 text-xs text-[var(--kivo-text-muted)]">
                    Minimal setup — optional course code and University Course Mode for syllabus alignment.
                  </p>
                </div>
                <Badge tone="learn">Release 1 Core Loop</Badge>
              </div>
              <form onSubmit={handleCreateSubject} className="mt-4 grid gap-3 md:grid-cols-4">
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Subject title (e.g. Corporate Finance)"
                  aria-label="Subject title"
                  required
                />
                <Input
                  value={courseCode}
                  onChange={(e) => setCourseCode(e.target.value)}
                  placeholder="Course code (optional)"
                  aria-label="Course code"
                />
                <select
                  value={goal}
                  onChange={(e) => setGoal(e.target.value as typeof goal)}
                  aria-label="Learning goal"
                  className="rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3 py-2 text-sm text-[var(--kivo-text)]"
                >
                  <option value="learn_subject">Learn a subject</option>
                  <option value="prepare_exam">Prepare for an exam</option>
                  <option value="understand_course">Understand a course</option>
                </select>
                <Button type="submit" disabled={!title.trim()}>Create subject</Button>
              </form>
              <label className="mt-3 inline-flex items-center gap-2 text-xs text-[var(--kivo-text-secondary)] cursor-pointer">
                <input
                  type="checkbox"
                  checked={courseMode}
                  onChange={(e) => setCourseMode(e.target.checked)}
                  className="accent-[#31b58d]"
                />
                Enable University Course Mode (align syllabus &amp; authorized PYQs)
              </label>
              {notice && (
                <p className="mt-3 text-xs text-[#73d7b5]" role="status">
                  {notice}
                </p>
              )}
            </Card>

            {subjects.length === 0 ? (
              <EmptyState
                icon={<BookOpen className="h-5 w-5" />}
                title="Start your learning loop"
                description="Create a subject above, then link PDF/DOCX/PPTX materials from your Knowledge Vault to generate an editable topic map, launch the hint-first tutor, and export study packs."
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {subjects.map((s) => (
                  <Card key={s.id} className="p-5 space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-base font-semibold">{s.title}</h3>
                        <p className="text-xs text-[var(--kivo-text-muted)]">
                          {s.goal.replaceAll("_", " ")}
                          {s.course_code ? ` · ${s.course_code}` : ""}
                        </p>
                      </div>
                      {s.university_course_mode && <Badge tone="lime">Course Mode</Badge>}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        variant={activeSubject?.id === s.id ? "primary" : "secondary"}
                        onClick={() => {
                          setActiveSubject(s);
                          setTab("tutor");
                        }}
                      >
                        Open AI Tutor
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => {
                          setActiveSubject(s);
                          setNotice("PDF/DOCX export ready via POST /api/v1/exports/download once authenticated.");
                        }}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                        Export Study Pack
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

        {/* AI TUTOR */}
        {tab === "tutor" && (
          <Card className="p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--kivo-border)] pb-4">
              <div>
                <h2 className="text-base font-semibold flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-[#31b58d]" aria-hidden="true" />
                  Evidence-grounded AI Tutor
                </h2>
                <p className="text-xs text-[var(--kivo-text-muted)]">
                  Default is hint-first (attempt before telling). Every citation resolves strictly to server-verified segments.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={tutorMode}
                  onChange={(e) => setTutorMode(e.target.value as TutorMode)}
                  aria-label="Tutor mode"
                  className="rounded-[8px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-2.5 py-1.5 text-xs text-[var(--kivo-text)]"
                >
                  {(Object.keys(MODE_LABELS) as TutorMode[]).map((m) => (
                    <option key={m} value={m}>
                      {MODE_LABELS[m]}
                    </option>
                  ))}
                </select>
                <select
                  value={depth}
                  onChange={(e) => setDepth(e.target.value as typeof depth)}
                  aria-label="Explanation depth"
                  className="rounded-[8px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-2.5 py-1.5 text-xs text-[var(--kivo-text)]"
                >
                  <option value="CONCISE">Concise</option>
                  <option value="STANDARD">Standard</option>
                  <option value="DEEP">Deep</option>
                </select>
              </div>
            </div>

            {messages.length === 0 ? (
              <div className="kivo-card-alt p-6 text-center text-sm text-[var(--kivo-text-secondary)]">
                {activeSubject
                  ? `Ask a question about "${activeSubject.title}". The tutor will guide you using your uploaded sources.`
                  : "Create or select a subject on the Subjects & Map tab to start a grounded tutor session."}
              </div>
            ) : (
              <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
                {messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`rounded-[12px] p-4 text-sm ${
                      m.role === "user"
                        ? "ml-auto max-w-[85%] bg-[#153d33] text-white border border-[#31b58d]/40"
                        : "max-w-[90%] bg-[var(--kivo-surface-alt)] text-[var(--kivo-text)] border border-[var(--kivo-border)]"
                    }`}
                  >
                    <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
                    {m.role === "assistant" && (
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        {m.evidenceStatus && <StatusBadge status={m.evidenceStatus} />}
                        {m.citations?.map((c) => (
                          <button
                            key={c.segment_id}
                            type="button"
                            onClick={() => setSelectedCitation(c)}
                            className="rounded-full border border-[#31b58d]/50 bg-[#153d33]/70 px-2.5 py-0.5 text-[11px] font-medium text-[#73d7b5] hover:bg-[#153d33] cursor-pointer"
                          >
                            [{c.tag}] {c.location_label}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={(e) => handleTutorSend(e, false)} className="flex flex-wrap gap-2">
              <Input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ask about a concept or share your first attempt…"
                className="flex-1 min-w-[240px]"
                disabled={!activeSubject || sending}
              />
              <Button type="submit" disabled={!activeSubject || !prompt.trim() || sending}>
                <Send className="h-4 w-4" aria-hidden="true" />
                {sending ? "Thinking…" : "Ask"}
              </Button>
              <Button
                type="button"
                variant="secondary"
                disabled={!activeSubject || !prompt.trim() || sending}
                onClick={(e) => handleTutorSend(e as unknown as React.FormEvent, true)}
              >
                Show direct answer
              </Button>
            </form>
          </Card>
        )}

        {/* PRACTICE */}
        {tab === "practice" && (
          <EmptyState
            icon={<Target className="h-5 w-5" />}
            title="Validated practice & misconceptions"
            description="Only APPROVED source-grounded questions enter scored mastery. Attempts are immutable, confidence is tracked separately, and flagged questions are excluded automatically."
          />
        )}

        {/* REVIEW */}
        {tab === "review" && (
          <EmptyState
            icon={<CalendarClock className="h-5 w-5" />}
            title="UTC spaced-review queue"
            description="Review intervals follow the deterministic v1.0 rule (1 / 3 / 7 / 14 / 30 days) with full reschedule, snooze, and remove controls."
          />
        )}

        {/* PROGRESS */}
        {tab === "progress" && (
          <Card className="p-6 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold">Honest mastery &amp; evidence status</h2>
              <Badge tone="warning">
                <HelpCircle className="h-3 w-3" aria-hidden="true" />
                Not enough evidence
              </Badge>
            </div>
            <p className="text-sm text-[var(--kivo-text-secondary)]">
              Per KIVO PDRD §8.4, a numeric mastery estimate is intentionally withheld until you complete
              at least <strong>5 valid scored attempts across 2 separate sessions</strong>. Confidence ratings
              remain a calibration signal and never inflate mastery.
            </p>
            <div className="grid gap-3 sm:grid-cols-3 text-xs text-[var(--kivo-text-secondary)]">
              <div className="kivo-card-alt p-3.5">
                <CheckCircle2 className="h-4 w-4 text-[#31b58d] mb-1.5" aria-hidden="true" />
                <p className="font-semibold text-[var(--kivo-text)]">40% Recent accuracy</p>
                <p className="mt-0.5">Exponential decay (30-day half-life)</p>
              </div>
              <div className="kivo-card-alt p-3.5">
                <CheckCircle2 className="h-4 w-4 text-[#73d7b5] mb-1.5" aria-hidden="true" />
                <p className="font-semibold text-[var(--kivo-text)]">35% Delayed recall</p>
                <p className="mt-0.5">Measured on spaced review sessions</p>
              </div>
              <div className="kivo-card-alt p-3.5">
                <CheckCircle2 className="h-4 w-4 text-[#c7ea63] mb-1.5" aria-hidden="true" />
                <p className="font-semibold text-[var(--kivo-text)]">25% Application</p>
                <p className="mt-0.5">Novel scenario transfer tasks</p>
              </div>
            </div>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
