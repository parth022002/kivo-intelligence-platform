"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  LineChart,
  Loader2,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";
import {
  apiRequest,
  KivoApiError,
  type InsightAnalysisMeta,
  type StudioArtifactDto,
  type WorkspaceDto,
} from "@/lib/api-client";

export default function InsightPage() {
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [datasets, setDatasets] = useState<StudioArtifactDto<InsightAnalysisMeta>[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

  const loadDatasets = useCallback(async (wsId: string) => {
    if (!wsId) return;
    try {
      const res = await apiRequest<{ items: StudioArtifactDto<InsightAnalysisMeta>[] }>(
        `/studios/insight/datasets?workspace_id=${encodeURIComponent(wsId)}`
      );
      setDatasets(res.items);
      setActiveId((prev) => (prev && res.items.some((d) => d.id === prev) ? prev : res.items[0]?.id ?? null));
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Failed to load datasets.");
    }
  }, []);

  useEffect(() => {
    void loadWorkspaces();
  }, [loadWorkspaces]);

  useEffect(() => {
    if (workspaceId) void loadDatasets(workspaceId);
  }, [workspaceId, loadDatasets]);

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId || !file) return;
    setAnalyzing(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("workspace_id", workspaceId);
      form.append("title", title.trim() || file.name);
      form.append("file", file);
      const created = await apiRequest<StudioArtifactDto<InsightAnalysisMeta>>(
        "/studios/insight/analyze",
        { method: "POST", body: form }
      );
      setDatasets((prev) => [created, ...prev]);
      setActiveId(created.id);
      setTitle("");
      setFile(null);
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "CSV analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleDelete(id: string) {
    setError(null);
    try {
      await apiRequest(`/studios/insight/datasets/${id}`, { method: "DELETE" });
      setDatasets((prev) => {
        const next = prev.filter((d) => d.id !== id);
        setActiveId((cur) => (cur === id ? next[0]?.id ?? null : cur));
        return next;
      });
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Delete failed.");
    }
  }

  const active = datasets.find((d) => d.id === activeId) ?? null;
  const previewHeaders = active?.metadata.preview_rows?.length
    ? Object.keys(active.metadata.preview_rows[0])
    : [];

  return (
    <AppShell title="Kivo Insight" subtitle="Deterministic CSV profiling, data-quality audits & visual KPIs">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-[12px] bg-[#153d33] text-[#d5f477]">
              <LineChart className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-semibold">CSV Dataset Auditor &amp; Profiler</h2>
                <Badge tone="insight">Live</Badge>
              </div>
              <p className="text-xs text-[var(--kivo-text-muted)]">
                Exact Python statistical profiling (max 5 MB / 10,000 rows) with honest caveats.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="insight-ws" className="text-xs text-[var(--kivo-text-muted)]">
              Workspace
            </label>
            <select
              id="insight-ws"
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
              Create a workspace first to upload and audit CSV datasets.
            </p>
            <Link href="/workspaces" className="mt-4 inline-flex rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]">
              Go to Workspaces
            </Link>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
            <div className="space-y-4">
              <Card className="p-5">
                <h3 className="text-sm font-semibold">Upload CSV Dataset</h3>
                <form onSubmit={handleAnalyze} className="mt-4 space-y-3">
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">
                      Analysis Title (optional)
                    </label>
                    <Input
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="e.g., Q4 Sales Cohort Audit"
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-medium text-[var(--kivo-text-secondary)]">
                      UTF-8 CSV File
                    </label>
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      required
                      onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                      className="mt-1 block w-full rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface)] px-3 py-2 text-xs text-[var(--kivo-text)]"
                    />
                  </div>
                  <Button type="submit" disabled={analyzing || !file || !workspaceId} className="w-full">
                    {analyzing ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Profiling Dataset…
                      </>
                    ) : (
                      <>
                        <UploadCloud className="h-4 w-4" />
                        Audit Dataset
                      </>
                    )}
                  </Button>
                </form>
              </Card>

              <Card className="p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--kivo-text-muted)]">
                  Saved Audits ({datasets.length})
                </h3>
                {datasets.length === 0 ? (
                  <p className="mt-3 text-xs text-[var(--kivo-text-muted)]">
                    No CSV datasets audited in this workspace yet.
                  </p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {datasets.map((d) => (
                      <li
                        key={d.id}
                        className={`flex items-center justify-between gap-2 rounded-[10px] border p-2.5 ${
                          d.id === activeId
                            ? "border-[#d5f477]/60 bg-[#153d33]/50"
                            : "border-[var(--kivo-border)] hover:bg-[var(--kivo-surface-alt)]"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => setActiveId(d.id)}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate text-sm font-medium">{d.title}</p>
                          <p className="truncate text-xs text-[var(--kivo-text-muted)]">
                            {d.metadata.row_count.toLocaleString()} rows · {d.metadata.column_count} cols
                          </p>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(d.id)}
                          aria-label={`Delete ${d.title}`}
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
                    Upload a CSV file on the left to compute exact row/column statistics, missingness,
                    duplicate rows, outliers, and an AI audit summary.
                  </p>
                </Card>
              ) : (
                <>
                  {/* KPI Strip */}
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {[
                      { label: "Rows Profiled", value: active.metadata.row_count.toLocaleString() },
                      { label: "Columns", value: String(active.metadata.column_count) },
                      { label: "Overall Missing", value: `${active.metadata.missing_pct}%` },
                      { label: "Duplicate Rows", value: String(active.metadata.duplicate_rows) },
                    ].map((kpi) => (
                      <Card key={kpi.label} className="p-4">
                        <p className="text-[11px] uppercase tracking-wider text-[var(--kivo-text-muted)]">
                          {kpi.label}
                        </p>
                        <p className="mt-1 text-2xl font-bold text-[#d5f477]">{kpi.value}</p>
                      </Card>
                    ))}
                  </div>

                  {/* Caveats */}
                  {active.metadata.caveats?.length > 0 && (
                    <Card className="border-amber-400/30 bg-amber-400/10 p-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                        Data Quality Caveats
                      </h4>
                      <ul className="mt-2 space-y-1 text-xs text-[var(--kivo-text-secondary)]">
                        {active.metadata.caveats.map((c, i) => (
                          <li key={i}>• {c}</li>
                        ))}
                      </ul>
                    </Card>
                  )}

                  {/* AI Summary */}
                  {active.metadata.ai_summary && (
                    <Card className="p-5">
                      <div className="flex items-center justify-between gap-2 mb-2">
                        <h4 className="text-sm font-semibold">AI Audit Summary</h4>
                        <Badge tone="insight">Grounded in exact stats</Badge>
                      </div>
                      <p className="whitespace-pre-wrap text-sm leading-relaxed text-[var(--kivo-text-secondary)]">
                        {active.metadata.ai_summary}
                      </p>
                    </Card>
                  )}

                  {/* Column Auditor Table + Completeness Bar */}
                  <Card className="p-5 overflow-x-auto">
                    <h4 className="text-sm font-semibold mb-3">Column Audit</h4>
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[var(--kivo-border)] text-[var(--kivo-text-muted)]">
                          <th className="py-2 pr-3">Column</th>
                          <th className="py-2 pr-3">Type</th>
                          <th className="py-2 pr-3">Completeness</th>
                          <th className="py-2 pr-3">Unique</th>
                          <th className="py-2 pr-3">Min / Median / Max</th>
                          <th className="py-2">Outliers</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--kivo-border)]">
                        {active.metadata.columns.map((col) => {
                          const completeness = Math.max(0, Math.round(100 - col.missing_pct));
                          return (
                            <tr key={col.name}>
                              <td className="py-2.5 pr-3 font-medium">{col.name}</td>
                              <td className="py-2.5 pr-3">
                                <Badge tone="neutral">{col.type}</Badge>
                              </td>
                              <td className="py-2.5 pr-3 min-w-[140px]">
                                <div className="flex items-center gap-2">
                                  <div className="h-2 flex-1 rounded-full bg-[var(--kivo-surface-alt)] overflow-hidden">
                                    <div
                                      className="h-full rounded-full bg-[#d5f477]"
                                      style={{ width: `${completeness}%` }}
                                    />
                                  </div>
                                  <span className="tabular-nums text-[var(--kivo-text-muted)]">
                                    {completeness}%
                                  </span>
                                </div>
                              </td>
                              <td className="py-2.5 pr-3 tabular-nums">{col.unique_count}</td>
                              <td className="py-2.5 pr-3 tabular-nums text-[var(--kivo-text-secondary)]">
                                {col.type === "numeric" && col.min !== null
                                  ? `${col.min} / ${col.median} / ${col.max}`
                                  : col.top_values[0]
                                  ? `Top: ${col.top_values[0].value} (${col.top_values[0].count})`
                                  : "—"}
                              </td>
                              <td className="py-2.5 tabular-nums">{col.outliers || "0"}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </Card>

                  {/* Accessible Data Preview Table */}
                  {active.metadata.preview_rows?.length > 0 && (
                    <Card className="p-5 overflow-x-auto">
                      <h4 className="text-sm font-semibold mb-3">Row Preview (First 10 Rows)</h4>
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[var(--kivo-border)] text-[var(--kivo-text-muted)]">
                            {previewHeaders.map((h) => (
                              <th key={h} className="py-2 pr-3 whitespace-nowrap">
                                {h}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--kivo-border)]">
                          {active.metadata.preview_rows.map((row, rIdx) => (
                            <tr key={rIdx}>
                              {previewHeaders.map((h) => (
                                <td key={h} className="py-2 pr-3 whitespace-nowrap text-[var(--kivo-text-secondary)]">
                                  {row[h] || "—"}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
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
