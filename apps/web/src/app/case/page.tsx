"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Briefcase,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Button, Card, Input, Textarea } from "@/components/ui/primitives";
import {
  apiRequest,
  KivoApiError,
  type CaseMemoMeta,
  type StudioArtifactDto,
  type WorkspaceDto,
} from "@/lib/api-client";

interface ScenarioDraft {
  name: string;
  revenue: string;
  cost: string;
  probability: string;
}

const DEFAULT_SCENARIOS: ScenarioDraft[] = [
  { name: "Best", revenue: "150000", cost: "90000", probability: "0.25" },
  { name: "Base", revenue: "110000", cost: "80000", probability: "0.50" },
  { name: "Worst", revenue: "70000", cost: "75000", probability: "0.25" },
];

export default function CasePage() {
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [memos, setMemos] = useState<StudioArtifactDto<CaseMemoMeta>[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [problem, setProblem] = useState("");
  const [framework, setFramework] = useState("Issue Tree + Unit Economics");
  const [unitLabel, setUnitLabel] = useState("USD");
  const [assumptionsText, setAssumptionsText] = useState("");
  const [scenarios, setScenarios] = useState<ScenarioDraft[]>(DEFAULT_SCENARIOS);

  const loadWorkspaces = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<{ items: WorkspaceDto[] }>("/workspaces");
      setWorkspaces(res.items);
      if (res.items.length > 0 && !workspaceId) setWorkspaceId(res.items[0].id);
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Failed to load workspaces.");
    } finally {
      setLoading(false);
    }
  }, [workspaceId]);

  const loadMemos = useCallback(async (wsId: string) => {
    if (!wsId) return;
    try {
      const res = await apiRequest<{ items: StudioArtifactDto<CaseMemoMeta>[] }>(
        `/studios/case/cases?workspace_id=${encodeURIComponent(wsId)}`
      );
      setMemos(res.items);
      setActiveId((prev) => (prev && res.items.some((m) => m.id === prev) ? prev : res.items[0]?.id ?? null));
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Failed to load case memos.");
    }
  }, []);

  useEffect(() => {
    void loadWorkspaces();
  }, [loadWorkspaces]);

  useEffect(() => {
    if (workspaceId) void loadMemos(workspaceId);
  }, [workspaceId, loadMemos]);

  function updateScenario(idx: number, field: keyof ScenarioDraft, value: string) {
    setScenarios((prev) => prev.map((s, i) => (i === idx ? { ...s, [field]: value } : s)));
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId || !title.trim() || !problem.trim()) return;
    setRunning(true);
    setError(null);
    try {
      const assumptions = assumptionsText
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean);
      const parsedScenarios = scenarios.map((s) => ({
        name: s.name.trim() || "Scenario",
        revenue: Number(s.revenue) || 0,
        cost: Number(s.cost) || 0,
        probability: Math.max(0, Math.min(1, Number(s.probability) || 0)),
      }));

      const created = await apiRequest<StudioArtifactDto<CaseMemoMeta>>("/studios/case/analyze", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: workspaceId,
          title: title.trim(),
          problem_statement: problem.trim(),
          framework,
          unit_label: unitLabel.trim() || "USD",
          assumptions,
          scenarios: parsedScenarios,
        }),
      });
      setMemos((prev) => [created, ...prev]);
      setActiveId(created.id);
      setTitle("");
      setProblem("");
      setAssumptionsText("");
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Case analysis failed.");
    } finally {
      setRunning(false);
    }
  }

  async function handleDelete(id: string) {
    setError(null);
    try {
      await apiRequest(`/studios/case/cases/${id}`, { method: "DELETE" });
      setMemos((prev) => {
        const next = prev.filter((m) => m.id !== id);
        setActiveId((cur) => (cur === id ? next[0]?.id ?? null : cur));
        return next;
      });
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Delete failed.");
    }
  }

  const active = memos.find((m) => m.id === activeId) ?? null;

  return (
    <AppShell title="Kivo Case" subtitle="Issue trees, deterministic scenario math & evidence-linked decision memos">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-[12px] bg-[#153d33] text-[#6dceaa]">
              <Briefcase className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-semibold">Case Reasoning &amp; Decision Analysis</h2>
                <Badge tone="case">Live</Badge>
              </div>
              <p className="text-xs text-[var(--kivo-text-muted)]">
                Separates verified Vault facts, explicit user assumptions, deterministic math &amp; recommendations.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="case-ws" className="text-xs text-[var(--kivo-text-muted)]">
              Workspace
            </label>
            <select
              id="case-ws"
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
              Create a workspace first to draft evidence-linked case memos.
            </p>
            <Link href="/workspaces" className="mt-4 inline-flex rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]">
              Go to Workspaces
            </Link>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[410px_1fr]">
            <div className="space-y-4">
              <Card className="p-5">
                <h3 className="text-sm font-semibold">New Case Analysis</h3>
                <form onSubmit={handleAnalyze} className="mt-4 space-y-3">
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Case Title</label>
                    <Input
                      required
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="e.g., Regional Expansion Decision"
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Problem Statement</label>
                    <Textarea
                      required
                      rows={3}
                      value={problem}
                      onChange={(e) => setProblem(e.target.value)}
                      placeholder="Should we launch in Tier-2 cities this year or defer 12 months?"
                      className="mt-1"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Framework</label>
                      <Input
                        value={framework}
                        onChange={(e) => setFramework(e.target.value)}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">Unit</label>
                      <Input
                        value={unitLabel}
                        onChange={(e) => setUnitLabel(e.target.value)}
                        placeholder="USD / INR"
                        className="mt-1"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">
                      Explicit Assumptions (one per line)
                    </label>
                    <Textarea
                      rows={2}
                      value={assumptionsText}
                      onChange={(e) => setAssumptionsText(e.target.value)}
                      placeholder={"CAC remains flat during Q1–Q2\nSupport headcount scales linearly"}
                      className="mt-1"
                    />
                  </div>

                  <div className="space-y-2 pt-1">
                    <p className="text-xs font-medium text-[var(--kivo-text-secondary)]">
                      Scenarios (Revenue, Cost, Prob.)
                    </p>
                    {scenarios.map((s, idx) => (
                      <div key={idx} className="grid grid-cols-4 gap-1.5">
                        <Input
                          value={s.name}
                          onChange={(e) => updateScenario(idx, "name", e.target.value)}
                          aria-label="Scenario name"
                        />
                        <Input
                          type="number"
                          value={s.revenue}
                          onChange={(e) => updateScenario(idx, "revenue", e.target.value)}
                          aria-label="Revenue"
                        />
                        <Input
                          type="number"
                          value={s.cost}
                          onChange={(e) => updateScenario(idx, "cost", e.target.value)}
                          aria-label="Cost"
                        />
                        <Input
                          type="number"
                          step="0.05"
                          min="0"
                          max="1"
                          value={s.probability}
                          onChange={(e) => updateScenario(idx, "probability", e.target.value)}
                          aria-label="Probability"
                        />
                      </div>
                    ))}
                    <p className="text-[11px] text-[var(--kivo-text-muted)]">
                      Probabilities summing to 1.0 compute exact Expected Value.
                    </p>
                  </div>

                  <Button type="submit" disabled={running || !workspaceId} className="w-full">
                    {running ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Building Decision Memo…
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-4 w-4" />
                        Generate Decision Memo
                      </>
                    )}
                  </Button>
                </form>
              </Card>

              <Card className="p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--kivo-text-muted)]">
                  Saved Memos ({memos.length})
                </h3>
                {memos.length === 0 ? (
                  <p className="mt-3 text-xs text-[var(--kivo-text-muted)]">
                    No case memos saved in this workspace yet.
                  </p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {memos.map((m) => (
                      <li
                        key={m.id}
                        className={`flex items-center justify-between gap-2 rounded-[10px] border p-2.5 ${
                          m.id === activeId
                            ? "border-[#6dceaa]/60 bg-[#153d33]/50"
                            : "border-[var(--kivo-border)] hover:bg-[var(--kivo-surface-alt)]"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => setActiveId(m.id)}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate text-sm font-medium">{m.title}</p>
                          <p className="truncate text-xs text-[var(--kivo-text-muted)]">
                            {m.metadata.framework}
                          </p>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(m.id)}
                          aria-label={`Delete ${m.title}`}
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

            <div className="space-y-4">
              {!active ? (
                <Card className="p-8 text-center">
                  <p className="text-sm text-[var(--kivo-text-secondary)]">
                    Submit a case problem on the left to compute exact best/base/worst scenarios,
                    an issue tree, blind spots, and an evidence-linked memo.
                  </p>
                </Card>
              ) : (
                <>
                  <Card className="p-6">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="text-xl font-bold">{active.title}</h3>
                        <p className="mt-1 text-sm text-[var(--kivo-text-secondary)]">
                          {active.metadata.problem_statement}
                        </p>
                      </div>
                      <Badge tone="case">{active.metadata.evidence_status}</Badge>
                    </div>
                    <div className="mt-4 rounded-[10px] border border-[var(--kivo-border)] bg-[var(--kivo-surface-alt)] p-4">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#6dceaa]">
                        Draft Recommendation (User Final Control)
                      </p>
                      <p className="mt-1.5 whitespace-pre-wrap text-sm leading-relaxed">
                        {active.metadata.recommendation}
                      </p>
                    </div>
                  </Card>

                  {/* Deterministic Scenario Table */}
                  {active.metadata.scenarios?.length > 0 && (
                    <Card className="p-5 overflow-x-auto">
                      <div className="flex items-center justify-between gap-2 mb-3">
                        <h4 className="text-sm font-semibold">
                          Deterministic Scenario Model ({active.metadata.unit_label})
                        </h4>
                        {active.metadata.expected_value !== null && (
                          <Badge tone="learn">
                            Expected Value: {active.metadata.expected_value.toLocaleString()}{" "}
                            {active.metadata.unit_label}
                          </Badge>
                        )}
                      </div>
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[var(--kivo-border)] text-[var(--kivo-text-muted)]">
                            <th className="py-2 pr-3">Scenario</th>
                            <th className="py-2 pr-3">Revenue</th>
                            <th className="py-2 pr-3">Cost</th>
                            <th className="py-2 pr-3">Net Value</th>
                            <th className="py-2 pr-3">Margin</th>
                            <th className="py-2">Prob.</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--kivo-border)] tabular-nums">
                          {active.metadata.scenarios.map((sc) => (
                            <tr key={sc.name}>
                              <td className="py-2.5 pr-3 font-medium">{sc.name}</td>
                              <td className="py-2.5 pr-3">{sc.revenue.toLocaleString()}</td>
                              <td className="py-2.5 pr-3">{sc.cost.toLocaleString()}</td>
                              <td
                                className={`py-2.5 pr-3 font-semibold ${
                                  sc.net_value >= 0 ? "text-[#73d7b5]" : "text-red-300"
                                }`}
                              >
                                {sc.net_value.toLocaleString()}
                              </td>
                              <td className="py-2.5 pr-3">
                                {sc.margin_pct !== null ? `${sc.margin_pct}%` : "—"}
                              </td>
                              <td className="py-2.5">{Math.round(sc.probability * 100)}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </Card>
                  )}

                  <div className="grid gap-4 md:grid-cols-2">
                    <Card className="p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#6dceaa]">
                        Issue Tree
                      </h4>
                      {active.metadata.issue_tree?.length ? (
                        <ul className="mt-2 space-y-1.5 text-xs text-[var(--kivo-text-secondary)]">
                          {active.metadata.issue_tree.map((item, i) => (
                            <li key={i}>• {item}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-[var(--kivo-text-muted)]">Not generated.</p>
                      )}
                    </Card>

                    <Card className="p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                        Explicit Assumptions
                      </h4>
                      {active.metadata.assumptions?.length ? (
                        <ul className="mt-2 space-y-1.5 text-xs text-[var(--kivo-text-secondary)]">
                          {active.metadata.assumptions.map((a, i) => (
                            <li key={i}>• {a}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-[var(--kivo-text-muted)]">None entered.</p>
                      )}
                    </Card>
                  </div>

                  {(active.metadata.framework_rationale ||
                    active.metadata.blind_spots?.length > 0 ||
                    active.metadata.tradeoffs?.length > 0) && (
                    <Card className="p-5 space-y-3 text-xs">
                      {active.metadata.framework_rationale && (
                        <div>
                          <h4 className="font-semibold text-sm">Framework Fit — {active.metadata.framework}</h4>
                          <p className="mt-1 text-[var(--kivo-text-secondary)]">
                            {active.metadata.framework_rationale}
                          </p>
                        </div>
                      )}
                      <div className="grid gap-4 md:grid-cols-2">
                        {active.metadata.tradeoffs?.length > 0 && (
                          <div>
                            <h5 className="font-semibold uppercase tracking-wider text-[var(--kivo-text-muted)]">
                              Trade-offs
                            </h5>
                            <ul className="mt-1.5 space-y-1 text-[var(--kivo-text-secondary)]">
                              {active.metadata.tradeoffs.map((t, i) => (
                                <li key={i}>• {t}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {active.metadata.blind_spots?.length > 0 && (
                          <div>
                            <h5 className="font-semibold uppercase tracking-wider text-amber-300">
                              Blind Spots
                            </h5>
                            <ul className="mt-1.5 space-y-1 text-[var(--kivo-text-secondary)]">
                              {active.metadata.blind_spots.map((b, i) => (
                                <li key={i}>• {b}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </Card>
                  )}

                  {active.metadata.citations?.length > 0 && (
                    <Card className="p-5">
                      <h4 className="text-sm font-semibold mb-3">Supporting Workspace Facts</h4>
                      <div className="space-y-2">
                        {active.metadata.citations.map((cit) => (
                          <div
                            key={`${cit.tag}-${cit.segment_id}`}
                            className="rounded-[10px] border border-[var(--kivo-border)] bg-[var(--kivo-surface-alt)] p-3 text-xs"
                          >
                            <div className="flex items-center gap-2 font-medium">
                              <Badge tone="case">[{cit.tag}]</Badge>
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
