"use client";

import { useCallback, useEffect, useState } from "react";
import { MessageSquarePlus, Sparkles, Trash2 } from "lucide-react";
import { AgenticChatPanel } from "@/components/agent/agentic-chat-panel";
import { AppShell } from "@/components/shell/app-shell";
import { Button, Card } from "@/components/ui/primitives";
import {
  apiRequest,
  type AgentThreadSummaryDto,
  type WorkspaceDto,
} from "@/lib/api-client";

export default function AssistantPage() {
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [threads, setThreads] = useState<AgentThreadSummaryDto[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string | null>(null);

  const loadThreads = useCallback(async (wsId: string) => {
    if (!wsId) return;
    const res = await apiRequest<{ items: AgentThreadSummaryDto[] }>(
      `/agent/threads?workspace_id=${encodeURIComponent(wsId)}`
    );
    setThreads(res.items);
  }, []);

  useEffect(() => {
    void apiRequest<{ items: WorkspaceDto[] }>("/workspaces").then((res) => {
      setWorkspaces(res.items);
      if (res.items.length > 0) setWorkspaceId(res.items[0].id);
    });
  }, []);

  useEffect(() => {
    if (workspaceId) void loadThreads(workspaceId);
  }, [workspaceId, loadThreads]);

  async function handleDelete(id: string) {
    await apiRequest(`/agent/threads/${id}`, { method: "DELETE" });
    setThreads((prev) => prev.filter((t) => t.id !== id));
    if (activeThreadId === id) setActiveThreadId(null);
  }

  return (
    <AppShell
      title="Kivo AI Copilot"
      subtitle="Cyclic Corrective Agentic RAG (BM25 + RRF · CRAG retry · Safe tools · Live SSE trace)"
    >
      <div className="grid gap-5 lg:grid-cols-[270px_1fr] min-h-[72vh]">
        {/* Threads sidebar */}
        <Card className="p-4 flex flex-col gap-3">
          <Button
            onClick={() => setActiveThreadId(null)}
            className="w-full"
            variant="secondary"
          >
            <MessageSquarePlus className="h-4 w-4" />
            New Agentic Chat
          </Button>

          {workspaces.length > 1 && (
            <select
              value={workspaceId}
              onChange={(e) => {
                setWorkspaceId(e.target.value);
                setActiveThreadId(null);
              }}
              aria-label="Filter threads by workspace"
              className="w-full rounded-[8px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-2.5 py-1.5 text-xs"
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>
                  {ws.name}
                </option>
              ))}
            </select>
          )}

          <div className="flex-1 overflow-y-auto space-y-1.5 pt-1">
            {threads.length === 0 ? (
              <div className="rounded-[10px] border border-dashed border-[var(--kivo-border)] p-4 text-center text-xs text-[var(--kivo-text-muted)]">
                <Sparkles className="mx-auto mb-1.5 h-4 w-4 text-[#73d7b5]" />
                Saved Agentic chats appear here.
              </div>
            ) : (
              threads.map((t) => (
                <div
                  key={t.id}
                  className={`flex items-center justify-between gap-2 rounded-[10px] border px-2.5 py-2 transition-colors ${
                    t.id === activeThreadId
                      ? "border-[#31b58d]/60 bg-[#153d33]/50"
                      : "border-[var(--kivo-border)] hover:bg-[var(--kivo-surface-alt)]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setActiveThreadId(t.id)}
                    className="min-w-0 flex-1 text-left"
                  >
                    <p className="truncate text-xs font-medium">{t.title}</p>
                    <p className="text-[10px] text-[var(--kivo-text-muted)]">
                      {t.message_count} messages
                    </p>
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(t.id)}
                    aria-label={`Delete ${t.title}`}
                    className="p-1 text-[var(--kivo-text-muted)] hover:text-red-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </Card>

        {/* Live Agentic RAG chat panel */}
        <Card className="p-0 overflow-hidden flex flex-col min-h-[72vh]">
          <AgenticChatPanel
            initialWorkspaceId={workspaceId}
            threadId={activeThreadId}
            onThreadUpdated={(id, title) => {
              setActiveThreadId(id);
              setThreads((prev) => {
                const exists = prev.some((t) => t.id === id);
                if (exists) {
                  return prev.map((t) =>
                    t.id === id ? { ...t, message_count: t.message_count + 2 } : t
                  );
                }
                return [
                  {
                    id,
                    workspace_id: workspaceId,
                    title,
                    message_count: 2,
                    created_at: new Date().toISOString(),
                    updated_at: new Date().toISOString(),
                  },
                  ...prev,
                ];
              });
            }}
          />
        </Card>
      </div>
    </AppShell>
  );
}
