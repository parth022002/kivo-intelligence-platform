"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Maximize2, Sparkles, X } from "lucide-react";
import { AgenticChatPanel } from "@/components/agent/agentic-chat-panel";

export function FloatingCopilot() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onOpen = () => setOpen(true);
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("kivo:open-copilot", onOpen);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("kivo:open-copilot", onOpen);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  // Hide floating widget on the dedicated full-page Agentic AI studio
  if (pathname === "/assistant") return null;

  return (
    <>
      {/* Modern floating Agentic AI launcher visible to every visitor */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open Kivo Agentic AI Chatbot"
          className="kivo-copilot-btn kivo-btn-press fixed bottom-5 right-5 z-50 inline-flex items-center gap-2.5 rounded-full border border-[#73d7b5]/60 bg-[linear-gradient(135deg,#153d33_0%,#1b6e57_60%,#1b9b7a_100%)] px-4 py-3 text-sm font-semibold text-white shadow-[0_12px_32px_rgba(0,0,0,0.45),0_0_24px_rgba(49,181,141,0.3)] hover:border-[#c7ea63]/75 transition-[transform,background-color,border-color] duration-150 cursor-pointer"
        >
          <span className="relative flex h-6 w-6 items-center justify-center rounded-full bg-[#c7ea63]/20 text-[#c7ea63]">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="kivo-ping-soft absolute inset-0 rounded-full border border-[#c7ea63]/70" />
            <span className="kivo-pulse-dot absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-[#c7ea63]" />
          </span>
          <span>Ask Kivo AI</span>
        </button>
      )}

      {/* Sleek floating Agentic RAG chat window */}
      {open && (
        <div
          role="dialog"
          aria-label="Kivo Agentic AI Chatbot"
          className="kivo-drawer-panel fixed inset-0 z-50 flex flex-col overflow-hidden bg-[var(--kivo-bg-elevated)] sm:inset-auto sm:bottom-5 sm:right-5 sm:h-[620px] sm:max-h-[calc(100vh-2.5rem)] sm:w-[420px] sm:rounded-[16px] sm:border sm:border-[var(--kivo-border-strong)] sm:shadow-[0_24px_64px_rgba(0,0,0,0.55)]"
        >
          <div className="flex items-center justify-between border-b border-[var(--kivo-border)] bg-[#153d33]/60 px-4 py-2.5">
            <Link
              href="/assistant"
              onClick={() => setOpen(false)}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#73d7b5] hover:text-white transition-colors"
            >
              <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Open full studio</span>
            </Link>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close Kivo AI Chatbot"
              className="rounded-[8px] p-1.5 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-white cursor-pointer"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <div className="flex-1 min-h-0">
            <AgenticChatPanel />
          </div>
        </div>
      )}
    </>
  );
}
