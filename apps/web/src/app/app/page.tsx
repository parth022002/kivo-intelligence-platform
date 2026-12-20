"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Briefcase,
  Compass,
  FolderKanban,
  Library,
  LineChart,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { NeonLiveStatus } from "@/components/realtime/neon-live-status";
import { apiRequest } from "@/lib/api-client";

interface HealthResponse {
  status: string;
  ai_provider: string;
  ai_configured: boolean;
  auth_mode?: string;
}

const quickSteps = [
  {
    label: "Create a workspace",
    desc: "Isolated container for documents, chats, and studio outputs.",
    href: "/workspaces",
    icon: FolderKanban,
  },
  {
    label: "Upload course or research files",
    desc: "PDF, DOCX, PPTX, or CSV with validation and local RapidOCR.",
    href: "/vault",
    icon: Library,
  },
  {
    label: "Ask Kivo Agentic AI",
    desc: "BM25 + RRF search, CRAG self-retry, safe math, and [S1] citations.",
    href: "/assistant",
    icon: Sparkles,
  },
];

const studios = [
  {
    name: "Learn",
    desc: "Topic maps, hint-first tutor, practice, and spaced review.",
    href: "/learn",
    icon: BookOpen,
    color: "#31b58d",
  },
  {
    name: "Research",
    desc: "Evidence matrices, contradictions, and cited synthesis.",
    href: "/research",
    icon: Compass,
    color: "#a6e9d2",
  },
  {
    name: "Insight",
    desc: "CSV profiling, duplicates, missingness, and outliers.",
    href: "/insight",
    icon: LineChart,
    color: "#d5f477",
  },
  {
    name: "Case",
    desc: "Issue trees, Best/Base/Worst scenarios, and decision memos.",
    href: "/case",
    icon: Briefcase,
    color: "#6dceaa",
  },
];

export default function AppHomePage() {
  const health = useQuery({
    queryKey: ["api-health"],
    queryFn: () => apiRequest<HealthResponse>("/health"),
    retry: false,
  });

  return (
    <AppShell title="Home" subtitle="Workspace overview">
      <div className="max-w-[960px] space-y-12 kivo-enter">
        {/* Minimal inline status strip — zero boxy clutter */}
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-b border-[var(--kivo-border)] pb-4 text-xs text-[var(--kivo-text-muted)]">
          <span className="inline-flex items-center gap-2">
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                health.data ? "bg-[#31b58d]" : health.isError ? "bg-amber-400" : "bg-slate-400"
              }`}
            />
            <span>
              API {health.data ? "online" : health.isError ? "waking up" : "checking…"}
            </span>
          </span>
          {health.data && (
            <>
              <span className="inline-flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-[#31b58d]" />
                <span>AI ({health.data.ai_provider}) {health.data.ai_configured ? "live" : "offline"}</span>
              </span>
              <span className="inline-flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-[#73d7b5]" />
                <span>{health.data.auth_mode === "poc" ? "POC mode" : "Auth active"}</span>
              </span>
            </>
          )}
          <div className="sm:ml-auto">
            <NeonLiveStatus />
          </div>
        </div>

        {/* Clean hairline quick actions */}
        <section>
          <h2 className="mb-2 text-sm font-medium text-[var(--kivo-text-secondary)]">
            Get started
          </h2>
          <div className="divide-y divide-[var(--kivo-border)] border-y border-[var(--kivo-border)]">
            {quickSteps.map((step) => {
              const Icon = step.icon;
              return (
                <Link
                  key={step.href}
                  href={step.href}
                  className="group flex items-center justify-between gap-4 py-4 px-1 hover:bg-[var(--kivo-surface-alt)]/50 transition-colors"
                >
                  <div className="flex items-center gap-3.5 min-w-0">
                    <Icon className="h-4 w-4 shrink-0 text-[#73d7b5]" aria-hidden="true" />
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[var(--kivo-text)]">{step.label}</p>
                      <p className="truncate text-xs text-[var(--kivo-text-muted)]">{step.desc}</p>
                    </div>
                  </div>
                  <ArrowRight
                    className="h-4 w-4 shrink-0 text-[var(--kivo-text-muted)] group-hover:text-[var(--kivo-text)] group-hover:translate-x-0.5 transition-transform"
                    aria-hidden="true"
                  />
                </Link>
              );
            })}
          </div>
        </section>

        {/* Minimal 2x2 hairline Studio grid */}
        <section>
          <h2 className="mb-2 text-sm font-medium text-[var(--kivo-text-secondary)]">
            Studios
          </h2>
          <div className="grid sm:grid-cols-2 border-y border-[var(--kivo-border)] divide-y divide-[var(--kivo-border)] sm:divide-y-0">
            {studios.map((s, idx) => {
              const Icon = s.icon;
              return (
                <Link
                  key={s.href}
                  href={s.href}
                  className={`group flex items-start justify-between gap-4 py-6 sm:px-5 hover:bg-[var(--kivo-surface-alt)]/50 transition-colors ${
                    idx % 2 === 0 ? "sm:pl-1 sm:border-r sm:border-[var(--kivo-border)]" : "sm:pr-1"
                  } ${idx >= 2 ? "sm:border-t sm:border-[var(--kivo-border)]" : ""}`}
                >
                  <div className="flex items-start gap-3">
                    <Icon className="mt-0.5 h-4 w-4 shrink-0" style={{ color: s.color }} aria-hidden="true" />
                    <div>
                      <p className="text-sm font-semibold text-[var(--kivo-text)]">{s.name}</p>
                      <p className="mt-1 text-xs leading-relaxed text-[var(--kivo-text-muted)]">
                        {s.desc}
                      </p>
                    </div>
                  </div>
                  <ArrowUpRight
                    className="mt-0.5 h-4 w-4 shrink-0 text-[var(--kivo-text-muted)] group-hover:text-[var(--kivo-text)] transition-colors"
                    aria-hidden="true"
                  />
                </Link>
              );
            })}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
