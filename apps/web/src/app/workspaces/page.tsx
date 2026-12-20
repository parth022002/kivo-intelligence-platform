"use client";

import { useEffect, useState } from "react";
import { FolderKanban, Plus, Trash2 } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { useActiveWorkspace } from "@/components/providers";
import { Badge, Button, Card, EmptyState, Input } from "@/components/ui/primitives";
import { apiRequest, type WorkspaceDto } from "@/lib/api-client";

export default function WorkspacesPage() {
  const { activeWorkspaceId, setActiveWorkspaceId } = useActiveWorkspace();
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiRequest<{ items: WorkspaceDto[] }>("/workspaces");
        if (cancelled) return;
        setWorkspaces(res.items);
        if (!activeWorkspaceId && res.items.length > 0) {
          setActiveWorkspaceId(res.items[0].id);
        }
      } catch (err) {
        if (!cancelled) {
          setStatusMsg(err instanceof Error ? err.message : "API offline — start FastAPI on :8000.");
        }
      } finally {
        if (!cancelled) setFetching(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    setStatusMsg(null);
    try {
      const ws = await apiRequest<WorkspaceDto>("/workspaces", {
        method: "POST",
        body: JSON.stringify({ name: name.trim(), description: description.trim() || null }),
      });
      setWorkspaces((prev) => [ws, ...prev]);
      setActiveWorkspaceId(ws.id);
      setName("");
      setDescription("");
      setStatusMsg(`Workspace "${ws.name}" created and saved to Neon Postgres.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not create workspace.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell
      title="Workspaces"
      subtitle="POC Mode (no login required) · Persisted directly in Neon Postgres"
    >
      <div className="space-y-6">
        <Card className="p-6">
          <h2 className="text-base font-semibold">Create a workspace</h2>
          <p className="mt-1 text-xs text-[var(--kivo-text-muted)]">
            Stored in Lakebase Postgres under the default POC owner with full workspace scoping and audit logging.
          </p>
          <form onSubmit={handleCreate} className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto]">
            <div>
              <label htmlFor="ws-name" className="mb-1 block text-xs font-medium text-[var(--kivo-text-secondary)]">
                Workspace name
              </label>
              <Input
                id="ws-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. PGDM Term 2 — Finance"
                required
              />
            </div>
            <div>
              <label htmlFor="ws-desc" className="mb-1 block text-xs font-medium text-[var(--kivo-text-secondary)]">
                Description (optional)
              </label>
              <Input
                id="ws-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Coursework, readings & practice"
              />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={loading || !name.trim()}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                {loading ? "Creating…" : "Create"}
              </Button>
            </div>
          </form>
          {statusMsg && (
            <p className="mt-3 text-xs text-[#73d7b5]" role="status">
              {statusMsg}
            </p>
          )}
        </Card>

        {fetching ? (
          <Card className="p-6 text-sm text-[var(--kivo-text-muted)]">Loading workspaces from Neon…</Card>
        ) : workspaces.length === 0 ? (
          <EmptyState
            icon={<FolderKanban className="h-5 w-5" />}
            title="No workspaces yet"
            description="Create your first workspace above — it saves immediately to Neon Postgres with no login required."
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {workspaces.map((ws) => (
              <Card key={ws.id} className="p-5 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-semibold truncate">{ws.name}</h3>
                    <Badge tone={activeWorkspaceId === ws.id ? "learn" : "neutral"}>{ws.role}</Badge>
                  </div>
                  {ws.description && (
                    <p className="mt-1.5 text-sm text-[var(--kivo-text-secondary)]">{ws.description}</p>
                  )}
                </div>
                <div className="flex items-center justify-between gap-2 pt-2 border-t border-[var(--kivo-border)]">
                  <Button
                    size="sm"
                    variant={activeWorkspaceId === ws.id ? "primary" : "secondary"}
                    onClick={() => setActiveWorkspaceId(ws.id)}
                  >
                    {activeWorkspaceId === ws.id ? "Active" : "Select"}
                  </Button>
                  <button
                    type="button"
                    className="inline-flex items-center gap-1 text-xs text-red-400 hover:underline cursor-pointer"
                    aria-label={`Delete ${ws.name}`}
                    onClick={async () => {
                      await apiRequest(`/workspaces/${ws.id}`, { method: "DELETE" });
                      setWorkspaces((prev) => prev.filter((item) => item.id !== ws.id));
                      if (activeWorkspaceId === ws.id) setActiveWorkspaceId(null);
                    }}
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Delete
                  </button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
