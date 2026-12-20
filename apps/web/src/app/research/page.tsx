"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Compass,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Button, Card, Input, Textarea } from "@/components/ui/primitives";
import {
  apiRequest,
  KivoApiError,
  type ResearchBriefMeta,
  type StudioArtifactDto,
  type WorkspaceDto,
} from "@/lib/api-client";

export default function ResearchPage() {
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [briefs, setBriefs] = useState<StudioArtifactDto<ResearchBriefMeta>[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [question, setQuestion] = useState("");
  const [population, setPopulation] = useState("");
  const [criteria, setCriteria] = useState("");

  const loadWorkspaces = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ items: WorkspaceDto[] }>("/workspaces");
      setWorkspaces(res.items);
      if (res.items.length > 0 && !workspaceId) {
        setWorkspaceId(res.items[0].id);
      }
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Failed to load workspaces.");
    } finally {
      setLoading(false);
    }
  }, [workspaceId]);

  const loadBriefs = useCallback(async (wsId: string) => {
    if (!wsId) return;
    try {
      const res = await apiRequest<{ items: StudioArtifactDto<ResearchBriefMeta>[] }>(
        `/studios/research/briefs?workspace_id=${encodeURIComponent(wsId)}`
      );
      setBriefs(res.items);
      setActiveId((prev) => (prev && res.items.some((b) => b.id === prev) ? prev : res.items[0]?.id ?? null));
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Failed to load research briefs.");
    }
  }, []);

  useEffect(() => {
    void loadWorkspaces();
  }, [loadWorkspaces]);

  useEffect(() => {
    if (workspaceId) void loadBriefs(workspaceId);
  }, [workspaceId, loadBriefs]);

  async function handleSynthesize(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId || !title.trim() || !question.trim()) return;
    setRunning(true);
    setError(null);
    try {
      const created = await apiRequest<StudioArtifactDto<ResearchBriefMeta>>(
        "/studios/research/synthesize",
        {
          method: "POST",
          body: JSON.stringify({
            workspace_id: workspaceId,
            title: title.trim(),
            question: question.trim(),
            population: population.trim() || null,
            criteria: criteria.trim() || null,
          }),
        }
      );
      setBriefs((prev) => [created, ...prev]);
      setActiveId(created.id);
      setTitle("");
      setQuestion("");
      setPopulation("");
      setCriteria("");
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Synthesis failed.");
    } finally {
      setRunning(false);
    }
  }

  async function handleDelete(id: string) {
    setError(null);
    try {
      await apiRequest(`/studios/research/briefs/${id}`, { method: "DELETE" });
      setBriefs((prev) => {
        const next = prev.filter((b) => b.id !== id);
        setActiveId((cur) => (cur === id ? next[0]?.id ?? null : cur));
        return next;
      });
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Delete failed.");
    }
  }

  const active = briefs.find((b) => b.id === activeId) ?? null;

  return (
    <AppShell title="Kivo Research" subtitle="Evidence matrices, contradiction checks & cited synthesis">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-[12px] bg-[#153d33] text-[#a6e9d2]">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-semibold">Research Brief &amp; Evidence Synthesis</h2>
                <Badge tone="research">Live</Badge>
              </div>
              <p className="text-xs text-[var(--kivo-text-muted)]">
                Compares only authorized Knowledge Vault sources using server-issued citation tags.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="research-ws" className="text-xs text-[var(--kivo-text-muted)]">
              Workspace
            </label>
            <select
              id="research-ws"
              value={workspaceId}
              onChange={(e) => setWorkspaceId(e.target.value)}
              className="rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface)] px-3 py-1.5 text-sm text-[var(--kivo-text)]"
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>
                  {ws.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && (
          <Card className="border-red-500/40 bg-red-500/10 p-3 text-sm text-red-200 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </Card>
        )}

        {!loading && workspaces.length === 0 ? (
          <Card className="p-8 text-center">
            <p className="text-sm text-[var(--kivo-text-secondary)]">
              Create a workspace and upload documents first to run evidence-backed synthesis.
            </p>
            <div className="mt-4 flex justify-center gap-3">
              <Link href="/workspaces" className="rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]">
                Go to Workspaces
              </Link>
              <Link href="/vault" className="rounded-[10px] border border-[var(--kivo-border-strong)] px-4 py-2 text-sm">
                Open Vault
              </Link>
            </div>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
            {/* Left column: Form + Saved Briefs */}
            <div className="space-y-4">
              <Card className="p-5">
                <h3 className="text-sm font-semibold">New Research Brief</h3>
                <form onSubmit={handleSynthesize} className="mt-4 space-y-3">
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Title</label>
                    <Input
                      required
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="e.g., Discount Rate Sensitivity Literature"
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Research Question</label>
                    <Textarea
                      required
                      rows={3}
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder="What evidence supports or contradicts using WACC for early-stage projects?"
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Population / Scope (optional)</label>
                    <Input
                      value={population}
                      onChange={(e) => setPopulation(e.target.value)}
                      placeholder="e.g., Emerging markets, 2018–2025"
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Inclusion / Exclusion Criteria (optional)</label>
                    <Textarea
                      rows={2}
                      value={criteria}
                      onChange={(e) => setCriteria(e.target.value)}
                      placeholder="Exclude opinion blogs; prefer empirical studies."
                      className="mt-1"
                    />
                  </div>
                  <Button type="submit" disabled={running || !workspaceId} className="w-full">
                    {running ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Synthesizing from Vault…
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-4 w-4" />
                        Run Cited Synthesis
                      </>
                    )}
                  </Button>
                </form>
              </Card>

              <Card className="p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--kivo-text-muted)]">
                  Saved Briefs ({briefs.length})
                </h3>
                {briefs.length === 0 ? (
                  <p className="mt-3 text-xs text-[var(--kivo-text-muted)]">
                    No briefs saved in this workspace yet.
                  </p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {briefs.map((b) => (
                      <li
                        key={b.id}
                        className={`flex items-center justify-between gap-2 rounded-[10px] border p-2.5 text-left transition-colors ${
                          b.id === activeId
                            ? "border-[#a6e9d2]/60 bg-[#153d33]/50"
                            : "border-[var(--kivo-border)] hover:bg-[var(--kivo-surface-alt)]"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => setActiveId(b.id)}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate text-sm font-medium">{b.title}</p>
                          <p className="truncate text-xs text-[var(--kivo-text-muted)]">
                            {b.metadata.evidence_status} · {b.metadata.citations?.length ?? 0} citation(s)
                          </p>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(b.id)}
                          aria-label={`Delete ${b.title}`}
                          className="rounded-[6px] p-1 text-[var(--kivo-text-muted)] hover:text-red-400"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>

            {/* Right column: Active Evidence Matrix & Synthesis */}
            <div className="space-y-4">
              {!active ? (
                <Card className="p-8 text-center">
                  <p className="text-sm text-[var(--kivo-text-secondary)]">
                    Submit a research brief on the left to generate a grounded evidence matrix and
                    contradiction analysis from your Knowledge Vault.
                  </p>
                </Card>
              ) : (
                <>
                  <Card className="p-6">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="text-xl font-bold">{active.title}</h3>
                        <p className="mt-1 text-sm text-[var(--kivo-text-secondary)]">
                          {active.metadata.question}
                        </p>
                      </div>
                      <Badge tone={active.metadata.evidence_status === "DIRECTLY_SUPPORTED" ? "learn" : "research"}>
                        {active.metadata.evidence_status}
                      </Badge>
                    </div>
                    <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed text-[var(--kivo-text)]">
                      {active.metadata.summary || active.content_markdown}
                    </p>
                    {active.metadata.invalid_citation_tags_stripped?.length > 0 && (
                      <p className="mt-3 text-xs text-amber-300">
                        Citation verifier stripped unverified tag(s):{" "}
                        {active.metadata.invalid_citation_tags_stripped.join(", ")}
                      </p>
                    )}
                  </Card>

                  <div className="grid gap-4 md:grid-cols-3">
                    <Card className="p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#73d7b5]">
                        Agreement
                      </h4>
                      {active.metadata.agreement?.length ? (
                        <ul className="mt-2.5 space-y-2 text-xs text-[var(--kivo-text-secondary)]">
                          {active.metadata.agreement.map((item, i) => (
                            <li key={i} className="flex gap-2">
                              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#73d7b5]" />
                              <span>{item}</span>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-[var(--kivo-text-muted)]">None identified.</p>
                      )}
                    </Card>

                    <Card className="p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                        Contradictions
                      </h4>
                      {active.metadata.contradictions?.length ? (
                        <ul className="mt-2.5 space-y-2 text-xs text-[var(--kivo-text-secondary)]">
                          {active.metadata.contradictions.map((item, i) => (
                            <li key={i} className="flex gap-2">
                              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
                              <span>{item}</span>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-[var(--kivo-text-muted)]">No direct conflicts found.</p>
                      )}
                    </Card>

                    <Card className="p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#a6e9d2]">
                        Evidence Gaps
                      </h4>
                      {active.metadata.evidence_gaps?.length ? (
                        <ul className="mt-2.5 space-y-2 text-xs text-[var(--kivo-text-secondary)]">
                          {active.metadata.evidence_gaps.map((item, i) => (
                            <li key={i}>• {item}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-[var(--kivo-text-muted)]">None recorded.</p>
                      )}
                    </Card>
                  </div>

                  {active.metadata.matrix_rows?.length > 0 && (
                    <Card className="p-5 overflow-x-auto">
                      <h4 className="text-sm font-semibold mb-3">Evidence Matrix</h4>
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[var(--kivo-border)] text-[var(--kivo-text-muted)]">
                            <th className="py-2 pr-3">Tag</th>
                            <th className="py-2 pr-3">Source</th>
                            <th className="py-2 pr-3">Finding</th>
                            <th className="py-2">Caveat</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--kivo-border)]">
                          {active.metadata.matrix_rows.map((row, idx) => (
                            <tr key={idx}>
                              <td className="py-2.5 pr-3 align-top">
                                <Badge tone="research">[{row.source_tag}]</Badge>
                              </td>
                              <td className="py-2.5 pr-3 align-top whitespace-nowrap">
                                <div className="font-medium">{row.source_title}</div>
                                <div className="text-[var(--kivo-text-muted)]">{row.location_label}</div>
                              </td>
                              <td className="py-2.5 pr-3 align-top text-[var(--kivo-text-secondary)]">
                                {row.finding}
                              </td>
                              <td className="py-2.5 align-top text-[var(--kivo-text-muted)]">
                                {row.caveat || "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </Card>
                  )}

                  {active.metadata.citations?.length > 0 && (
                    <Card className="p-5">
                      <h4 className="text-sm font-semibold mb-3">Verified Citations</h4>
                      <div className="space-y-2.5">
                        {active.metadata.citations.map((cit) => (
                          <div
                            key={`${cit.tag}-${cit.segment_id}`}
                            className="rounded-[10px] border border-[var(--kivo-border)] bg-[var(--kivo-surface-alt)] p-3 text-xs"
                          >
                            <div className="flex items-center gap-2 font-medium">
                              <Badge tone="learn">[{cit.tag}]</Badge>
                              <span>{cit.source_title}</span>
                              <span className="text-[var(--kivo-text-muted)]">· {cit.location_label}</span>
                            </div>
                            <p className="mt-1.5 text-[var(--kivo-text-secondary)]">“{cit.excerpt}”</p>
                          </div>
                        ))}
                      </div>
                    </Card>
                  )}
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
