"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Bot,
  ChevronDown,
  ChevronRight,
  Loader2,
  Send,
  Sparkles,
  User,
} from "lucide-react";
import { Badge, Button } from "@/components/ui/primitives";
import {
  API_BASE_URL,
  apiRequest,
  KivoApiError,
  type AgentMessageDto,
  type AgentTraceStep,
  type WorkspaceDto,
} from "@/lib/api-client";

const QUICK_PROMPTS = [
  "List uploaded sources in this workspace",
  "Summarize the main concepts across my documents",
  "Compare key claims and flag contradictions",
  "Calculate (150000 * 1.12^3) - 100000",
];

function TraceInspector({ msg }: { msg: AgentMessageDto }) {
  const [open, setOpen] = useState(false);
  const steps = msg.trace ?? [];
  if (steps.length === 0) return null;

  return (
    <div className="mt-2.5 border-t border-[var(--kivo-border)] pt-2">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[var(--kivo-text-muted)] hover:text-[var(--kivo-text)] transition-colors"
      >
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        <span>
          Agent trace · {steps.length} step(s)
          {msg.retries ? ` · ${msg.retries} CRAG retry` : ""}
          {typeof msg.groundedness === "number" ? ` · ${Math.round(msg.groundedness * 100)}% grounded` : ""}
          {typeof msg.latency_ms === "number" ? ` · ${msg.latency_ms} ms` : ""}
        </span>
      </button>

      {open && (
        <div className="mt-2 space-y-1.5 rounded-[10px] border border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)] p-2.5 text-[11px]">
          {msg.sub_queries && msg.sub_queries.length > 0 && (
            <p className="text-[var(--kivo-text-muted)]">
              <strong className="text-[var(--kivo-text-secondary)]">Sub-queries:</strong>{" "}
              {msg.sub_queries.join(" · ")}
            </p>
          )}
          <ol className="space-y-1">
            {steps.map((s, idx) => (
              <li key={idx} className="flex items-start justify-between gap-2 text-[var(--kivo-text-secondary)]">
                <span>
                  <code className="text-[#73d7b5]">{s.tool}</code> — {s.summary}
                </span>
                <span className="shrink-0 tabular-nums text-[var(--kivo-text-muted)]">
                  {s.latency_ms}ms
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

export function AgenticChatPanel({
  initialWorkspaceId,
  threadId,
  onThreadUpdated,
}: {
  initialWorkspaceId?: string;
  threadId?: string | null;
  onThreadUpdated?: (newThreadId: string, title: string) => void;
}) {
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceId, setWorkspaceId] = useState(initialWorkspaceId ?? "");
  const [activeThreadId, setActiveThreadId] = useState<string | null>(threadId ?? null);
  const [messages, setMessages] = useState<AgentMessageDto[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [liveSteps, setLiveSteps] = useState<AgentTraceStep[]>([]);
  const [error, setError] = useState<string | null>(null);
  const scrollEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setActiveThreadId(threadId ?? null);
    if (!threadId) {
      setMessages([]);
      return;
    }
    void apiRequest<{ messages: AgentMessageDto[] }>(`/agent/threads/${threadId}`)
      .then((res) => setMessages(res.messages ?? []))
      .catch((err) => setError(err instanceof KivoApiError ? err.message : "Failed to load thread."));
  }, [threadId]);

  useEffect(() => {
    void apiRequest<{ items: WorkspaceDto[] }>("/workspaces")
      .then((res) => {
        setWorkspaces(res.items);
        if (!workspaceId && res.items.length > 0) {
          setWorkspaceId(initialWorkspaceId || res.items[0].id);
        }
      })
      .catch(() => {
        // Show clean error only on send if API is waking up
      });
  }, [initialWorkspaceId, workspaceId]);

  useEffect(() => {
    if (initialWorkspaceId) setWorkspaceId(initialWorkspaceId);
  }, [initialWorkspaceId]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, liveSteps.length, streaming]);

  const sendMessage = useCallback(
    async (rawText: string) => {
      const text = rawText.trim();
      if (!text || streaming) return;
      if (!workspaceId) {
        setError("Create a workspace first under Workspaces before starting a chat.");
        return;
      }

      setError(null);
      setInput("");
      setStreaming(true);
      setLiveSteps([]);

      const userMsg: AgentMessageDto = {
        role: "user",
        content: text,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);

      try {
        const res = await fetch(`${API_BASE_URL}/agent/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            workspace_id: workspaceId,
            message: text,
            thread_id: activeThreadId,
          }),
        });

        if (!res.ok || !res.body) {
          throw new Error(`Stream request failed (${res.status})`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() ?? "";

          for (const block of blocks) {
            const dataLine = block
              .split("\n")
              .find((l) => l.startsWith("data:"))
              ?.slice(5)
              .trim();
            if (!dataLine) continue;
            const payload = JSON.parse(dataLine) as {
              event: string;
              node?: string;
              tool?: string;
              summary?: string;
              result_count?: number;
              latency_ms?: number;
              thread_id?: string;
              title?: string;
              message?: AgentMessageDto | string;
            };

            if (payload.event === "done" && payload.message && typeof payload.message === "object") {
              setMessages((prev) => [...prev, payload.message as AgentMessageDto]);
              if (payload.thread_id) {
                setActiveThreadId(payload.thread_id);
                onThreadUpdated?.(payload.thread_id, payload.title ?? text.slice(0, 60));
              }
              setLiveSteps([]);
            } else if (payload.event === "error") {
              setError(typeof payload.message === "string" ? payload.message : "Agent encountered an error.");
            } else if (payload.tool && payload.summary) {
              setLiveSteps((prev) => [
                ...prev,
                {
                  node: payload.node ?? payload.event,
                  tool: payload.tool ?? "step",
                  summary: payload.summary ?? "",
                  result_count: payload.result_count ?? 0,
                  latency_ms: payload.latency_ms ?? 0,
                },
              ]);
            }
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Agentic chat failed.");
      } finally {
        setStreaming(false);
      }
    },
    [activeThreadId, onThreadUpdated, streaming, workspaceId]
  );

  return (
    <div className="flex h-full min-h-0 flex-col">
      {/* Header bar with workspace selector */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--kivo-border)] px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#153d33] text-[#73d7b5]">
            <Sparkles className="h-4 w-4" aria-hidden="true" />
          </span>
          <div>
            <p className="text-sm font-semibold leading-tight">Kivo Agentic AI</p>
            <p className="text-[11px] text-[var(--kivo-text-muted)]">
              BM25 + RRF · CRAG self-retry · Safe Calc · Verified citations
            </p>
          </div>
        </div>
        <select
          value={workspaceId}
          onChange={(e) => {
            setWorkspaceId(e.target.value);
            setActiveThreadId(null);
            setMessages([]);
          }}
          aria-label="Select workspace"
          className="rounded-[8px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface)] px-2.5 py-1 text-xs text-[var(--kivo-text)]"
        >
          {workspaces.length === 0 ? (
            <option value="">No workspaces yet</option>
          ) : (
            workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name}
              </option>
            ))
          )}
        </select>
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 && !streaming && (
          <div className="kivo-enter py-4 text-center space-y-3.5">
            <div className="mx-auto inline-flex h-11 w-11 items-center justify-center rounded-[14px] bg-[#153d33] text-[#73d7b5]">
              <Bot className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h3 className="text-base font-semibold">Ask across your Knowledge Vault</h3>
              <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-[var(--kivo-text-secondary)]">
                Plans search sub-queries, fuses BM25 rankings via RRF, retries automatically when
                evidence is weak (CRAG), runs AST-safe math, and verifies every citation tag.
              </p>
            </div>
            {workspaces.length === 0 ? (
              <div className="pt-1">
                <a
                  href="/workspaces"
                  className="inline-flex items-center gap-1.5 rounded-[10px] bg-[#31b58d] px-4 py-2 text-xs font-semibold text-[#0f2922] hover:bg-[#3dc49b] transition-colors"
                >
                  Create your first workspace →
                </a>
              </div>
            ) : (
              <div className="flex flex-wrap justify-center gap-2 pt-1">
                {QUICK_PROMPTS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => void sendMessage(q)}
                    className="rounded-full border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3 py-1.5 text-xs text-[var(--kivo-text-secondary)] hover:border-[#31b58d] hover:text-[var(--kivo-text)] transition-colors cursor-pointer"
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`kivo-enter flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {msg.role === "assistant" && (
              <span className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-[8px] bg-[#153d33] text-[#73d7b5]">
                <Bot className="h-4 w-4" aria-hidden="true" />
              </span>
            )}
            <div
              className={`max-w-[85%] rounded-[12px] px-4 py-3 text-sm leading-relaxed ${
                msg.role === "user"
                  ? "bg-[#31b58d] text-[#0f2922] font-medium"
                  : "border border-[var(--kivo-border)] bg-[var(--kivo-surface)] text-[var(--kivo-text)]"
              }`}
            >
              {msg.role === "assistant" && msg.evidence_status && (
                <div className="mb-2 flex flex-wrap items-center gap-1.5">
                  <Badge tone={msg.evidence_status === "DIRECTLY_SUPPORTED" ? "learn" : msg.response_type === "ABSTENTION" ? "warning" : "research"}>
                    {msg.evidence_status.replaceAll("_", " ")}
                  </Badge>
                  {msg.intent && <Badge tone="neutral">{msg.intent}</Badge>}
                </div>
              )}
              <p className="whitespace-pre-wrap">{msg.content}</p>

              {msg.role === "assistant" && msg.citations && msg.citations.length > 0 && (
                <div className="mt-3 space-y-1.5">
                  {msg.citations.map((cit) => (
                    <div
                      key={`${cit.tag}-${cit.segment_id}`}
                      className="rounded-[8px] border border-[var(--kivo-border)] bg-[var(--kivo-surface-alt)] px-2.5 py-2 text-[11px]"
                    >
                      <span className="font-semibold text-[#73d7b5]">[{cit.tag}]</span>{" "}
                      <span className="font-medium text-[var(--kivo-text)]">{cit.source_title}</span>{" "}
                      <span className="text-[var(--kivo-text-muted)]">· {cit.location_label}</span>
                      <p className="mt-1 text-[var(--kivo-text-secondary)]">“{cit.excerpt}”</p>
                    </div>
                  ))}
                </div>
              )}

              {msg.role === "assistant" &&
                msg.invalid_citation_tags_stripped &&
                msg.invalid_citation_tags_stripped.length > 0 && (
                  <p className="mt-2 text-[11px] text-amber-300">
                    Stripped unverified tag(s): {msg.invalid_citation_tags_stripped.join(", ")}
                  </p>
                )}

              {msg.role === "assistant" && <TraceInspector msg={msg} />}
            </div>
            {msg.role === "user" && (
              <span className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-[8px] bg-[var(--kivo-surface-alt)] border border-[var(--kivo-border)] text-[var(--kivo-text-secondary)]">
                <User className="h-4 w-4" aria-hidden="true" />
              </span>
            )}
          </div>
        ))}

        {/* Live SSE reasoning timeline */}
        {streaming && (
          <div className="kivo-enter rounded-[12px] border border-[#31b58d]/40 bg-[#153d33]/25 p-3.5 text-xs space-y-2">
            <div className="flex items-center gap-2 font-medium text-[#73d7b5]">
              <span className="kivo-pulse-dot inline-block h-2 w-2 rounded-full bg-[#c7ea63]" />
              <span>Agentic RAG running live…</span>
            </div>
            {liveSteps.length > 0 && (
              <ul className="space-y-1 pl-4 text-[var(--kivo-text-secondary)]">
                {liveSteps.map((s, idx) => (
                  <li key={idx}>
                    <code className="text-[#c7ea63]">{s.tool}</code> — {s.summary}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {error && (
          <div className="flex items-center gap-2 rounded-[10px] border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-200">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        <div ref={scrollEndRef} />
      </div>

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage(input);
        }}
        className="border-t border-[var(--kivo-border)] p-3"
      >
        <div className="flex items-center gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question, compare sources, list files, or calculate…"
            disabled={streaming}
            className="flex-1 rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3.5 py-2.5 text-sm text-[var(--kivo-text)] placeholder:text-[var(--kivo-text-muted)]"
          />
          <Button type="submit" disabled={streaming || !input.trim()} className="shrink-0">
            {streaming ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            <span className="hidden sm:inline">Send</span>
          </Button>
        </div>
      </form>
    </div>
  );
}
