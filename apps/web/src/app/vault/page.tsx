"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, FileUp, Library, Search, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { useActiveWorkspace } from "@/components/providers";
import { Badge, Button, Card, EmptyState, Input, StatusBadge } from "@/components/ui/primitives";
import { apiRequest, type SourceDto } from "@/lib/api-client";

const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".pptx"];
const MAX_BYTES = 25 * 1024 * 1024;

interface SearchHit {
  tag: string;
  segment_id: string;
  source_id: string;
  source_title: string;
  location_label: string;
  content: string;
  score: number;
}

export default function KnowledgeVaultPage() {
  const { activeWorkspaceId } = useActiveWorkspace();
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [rightsConfirmed, setRightsConfirmed] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [sources, setSources] = useState<SourceDto[]>([]);

  const [query, setQuery] = useState("");
  const [searchHits, setSearchHits] = useState<SearchHit[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!activeWorkspaceId) {
      setSources([]);
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiRequest<{ items: SourceDto[] }>(
          `/sources?workspace_id=${encodeURIComponent(activeWorkspaceId)}`
        );
        if (!cancelled) setSources(res.items);
      } catch {
        // Leave empty if API is offline
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [activeWorkspaceId]);

  function handleFileChange(nextFile: File | null) {
    setUploadError(null);
    setUploadMsg(null);
    if (!nextFile) {
      setFile(null);
      return;
    }
    const lower = nextFile.name.toLowerCase();
    if (!ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
      setUploadError("Unsupported format. Release 1 accepts text-layer PDF (.pdf), DOCX (.docx), and PPTX (.pptx) only.");
      setFile(null);
      return;
    }
    if (nextFile.size > MAX_BYTES) {
      setUploadError("File exceeds the 25 MB Release 1 limit (ADR-0006).");
      setFile(null);
      return;
    }
    setFile(nextFile);
    if (!title) {
      setTitle(nextFile.name.replace(/\.[^.]+$/, ""));
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file || !rightsConfirmed) return;
    if (!activeWorkspaceId) {
      setUploadError("Select or create an active workspace first on the Workspaces page.");
      return;
    }
    setUploading(true);
    setUploadError(null);
    setUploadMsg(null);
    try {
      const form = new FormData();
      form.append("workspace_id", activeWorkspaceId);
      form.append("title", title.trim() || file.name);
      form.append("rights_confirmation", "true");
      form.append("file", file);

      const res = await apiRequest<{ source: SourceDto; job_status: string }>("/sources/direct-upload", {
        method: "POST",
        body: form,
      });
      setSources((prev) => [res.source, ...prev]);
      setUploadMsg(`"${res.source.title}" processed with status: ${res.source.status}.`);
      setFile(null);
      setTitle("");
      setRightsConfirmed(false);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim() || !activeWorkspaceId) return;
    setSearching(true);
    try {
      const res = await apiRequest<{ items: SearchHit[] }>("/vault/search", {
        method: "POST",
        body: JSON.stringify({ workspace_id: activeWorkspaceId, query: query.trim() }),
      });
      setSearchHits(res.items);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setSearching(false);
    }
  }

  return (
    <AppShell
      title="Knowledge Vault"
      subtitle="Immutable private uploads · PDF, DOCX, PPTX · Max 25 MB · Page & slide coordinates preserved"
    >
      <div className="space-y-6">
        {/* Upload card */}
        <Card className="p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">Upload a source document</h2>
              <p className="mt-1 text-xs text-[var(--kivo-text-muted)]">
                Validated server-side: extension, MIME, magic bytes, macro block, zip-bomb cap &amp; SHA-256 integrity.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              <Badge tone="neutral">PDF ≤ 150 pages</Badge>
              <Badge tone="neutral">PPTX ≤ 100 slides</Badge>
              <Badge tone="neutral">DOCX</Badge>
              <Badge tone="warning">OCR off (R1)</Badge>
            </div>
          </div>

          <form onSubmit={handleUpload} className="mt-5 space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label htmlFor="src-title" className="mb-1 block text-xs font-medium text-[var(--kivo-text-secondary)]">
                  Source title
                </label>
                <Input
                  id="src-title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Week 3 — Capital Budgeting Slides"
                />
              </div>
              <div>
                <label htmlFor="src-file" className="mb-1 block text-xs font-medium text-[var(--kivo-text-secondary)]">
                  Choose file (.pdf, .docx, .pptx)
                </label>
                <input
                  id="src-file"
                  type="file"
                  accept=".pdf,.docx,.pptx"
                  onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
                  className="block w-full rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3 py-1.5 text-sm text-[var(--kivo-text)] file:mr-3 file:rounded-[6px] file:border-0 file:bg-[#153d33] file:px-3 file:py-1 file:text-xs file:font-semibold file:text-[#73d7b5]"
                />
              </div>
            </div>

            <label className="flex items-start gap-2.5 text-xs text-[var(--kivo-text-secondary)] cursor-pointer">
              <input
                type="checkbox"
                checked={rightsConfirmed}
                onChange={(e) => setRightsConfirmed(e.target.checked)}
                className="mt-0.5 accent-[#31b58d]"
              />
              <span>
                I confirm that I have the right or permission to upload and process this material in my private Kivo workspace.
              </span>
            </label>

            {uploadError && (
              <div role="alert" className="flex items-center gap-2 rounded-[10px] border border-red-500/40 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-200">
                <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{uploadError}</span>
              </div>
            )}
            {uploadMsg && (
              <div role="status" className="flex items-center gap-2 rounded-[10px] border border-[#31b58d]/40 bg-[#31b58d]/10 px-3.5 py-2.5 text-xs text-[#73d7b5]">
                <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{uploadMsg}</span>
              </div>
            )}

            <Button type="submit" disabled={!file || !rightsConfirmed || uploading}>
              <FileUp className="h-4 w-4" aria-hidden="true" />
              {uploading ? "Validating & parsing…" : "Upload & ingest source"}
            </Button>
          </form>
        </Card>

        {/* Permission-aware hybrid search */}
        <Card className="p-6">
          <h2 className="text-base font-semibold">Search authorized segments</h2>
          <p className="mt-1 text-xs text-[var(--kivo-text-muted)]">
            Hybrid lexical + semantic retrieval scoped strictly to your active workspace before ranking.
          </p>
          <form onSubmit={handleSearch} className="mt-4 flex gap-2">
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search concepts, formulas, definitions, or page passages…"
              aria-label="Search Knowledge Vault"
            />
            <Button type="submit" variant="secondary" disabled={searching || !activeWorkspaceId}>
              <Search className="h-4 w-4" aria-hidden="true" />
              {searching ? "Searching…" : "Search"}
            </Button>
          </form>
          {searchHits.length > 0 && (
            <div className="mt-4 space-y-2.5">
              {searchHits.map((h) => (
                <div key={h.segment_id} className="kivo-card-alt p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-[#73d7b5]">
                      [{h.tag}] {h.source_title} · {h.location_label}
                    </span>
                    <Badge tone="neutral">Relevance {h.score.toFixed(2)}</Badge>
                  </div>
                  <p className="mt-2 text-sm text-[var(--kivo-text-secondary)]">{h.content}</p>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Sources list */}
        {sources.length === 0 ? (
          <EmptyState
            icon={<Library className="h-5 w-5" />}
            title="No sources uploaded in this session yet"
            description="Upload a text-layer PDF, DOCX, or PPTX above. Scanned image-only pages are flagged explicitly as PARTIAL / LOW_TEXT_LAYER_NEEDS_OCR."
          />
        ) : (
          <div className="space-y-3">
            {sources.map((src) => (
              <Card key={src.id} className="p-4 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <h3 className="text-sm font-semibold">{src.title}</h3>
                    <StatusBadge status={src.status} />
                  </div>
                  <p className="mt-1 text-xs text-[var(--kivo-text-muted)]">
                    {src.original_filename} · {src.source_type.toUpperCase()} ·{" "}
                    {(src.size_bytes / 1024).toFixed(1)} KB
                    {src.page_count ? ` · ${src.page_count} page(s)/slide(s)` : ""}
                  </p>
                  {src.warnings.length > 0 && (
                    <p className="mt-1.5 text-xs text-amber-300">
                      Warning: {src.warnings[0].message}
                    </p>
                  )}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
