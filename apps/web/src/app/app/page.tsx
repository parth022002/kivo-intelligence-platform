"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Compass,
  FolderKanban,
  Library,
  LineChart,
  ShieldAlert,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Card, StatusBadge } from "@/components/ui/primitives";
import { apiRequest } from "@/lib/api-client";
import { NeonLiveStatus } from "@/components/realtime/neon-live-status";

interface HealthResponse {
  status: string;
  service: string;
  env: string;
  auth_mode?: string;
  ai_provider: string;
  ai_configured: boolean;
  auth_configured: boolean;
}

export default function AppHomePage() {
  const health = useQuery({
    queryKey: ["api-health"],
    queryFn: () => apiRequest<HealthResponse>("/health"),
    retry: false,
  });

  return (
    <AppShell
      title="Home"
      subtitle="Learn. Discover. Understand. — Workspace overview"
    >
      <div className="space-y-6">
        {/* Live system readiness strip */}
        <Card className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-[10px] bg-[#153d33] text-[#31b58d]">
                <Activity className="h-5 w-5" aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-sm font-semibold">Platform connection status</h2>
                <p className="text-xs text-[var(--kivo-text-muted)]">
                  Live probe against <code className="text-[var(--kivo-text-secondary)]">/api/v1/health</code>
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {health.isLoading && <Badge tone="neutral">Checking API…</Badge>}
              {health.isError && (
                <Badge tone="warning">
                  <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                  API offline or waking up (retry in a moment)
                </Badge>
              )}
              {health.data && (
                <>
                  <StatusBadge status="ready" />
                  <Badge tone="learn">
                    Auth: {health.data.auth_mode === "poc" ? "POC Mode (no login)" : health.data.auth_configured ? "Configured" : "Keys pending"}
                  </Badge>
                  <Badge tone={health.data.ai_configured ? "learn" : "warning"}>
                    AI ({health.data.ai_provider}): {health.data.ai_configured ? "Live" : "Key pending"}
                  </Badge>
                </>
              )}
              <NeonLiveStatus />
            </div>
          </div>
        </Card>

        {/* Quick actions */}
        <div className="grid gap-4 md:grid-cols-3">
          <Link href="/workspaces" className="kivo-card p-5 hover:border-[var(--kivo-teal-bright)] transition-colors">
            <div className="flex items-center justify-between">
              <FolderKanban className="h-5 w-5 text-[#31b58d]" aria-hidden="true" />
              <ArrowRight className="h-4 w-4 text-[var(--kivo-text-muted)]" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold">1. Create a workspace</h3>
            <p className="mt-1 text-sm text-[var(--kivo-text-secondary)]">
              Organize subjects, sources, and progress inside a private isolated container.
            </p>
          </Link>
          <Link href="/vault" className="kivo-card p-5 hover:border-[var(--kivo-teal-bright)] transition-colors">
            <div className="flex items-center justify-between">
              <Library className="h-5 w-5 text-[#73d7b5]" aria-hidden="true" />
              <ArrowRight className="h-4 w-4 text-[var(--kivo-text-muted)]" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold">2. Upload course sources</h3>
            <p className="mt-1 text-sm text-[var(--kivo-text-secondary)]">
              Add PDF, DOCX, or PPTX files with validation, page/slide coordinates, and search.
            </p>
          </Link>
          <Link href="/learn" className="kivo-card p-5 hover:border-[var(--kivo-teal-bright)] transition-colors">
            <div className="flex items-center justify-between">
              <BookOpen className="h-5 w-5 text-[#c7ea63]" aria-hidden="true" />
              <ArrowRight className="h-4 w-4 text-[var(--kivo-text-muted)]" aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold">3. Start Kivo Learn</h3>
            <p className="mt-1 text-sm text-[var(--kivo-text-secondary)]">
              Build an editable topic map, study with the hint-first tutor, practice, and review.
            </p>
          </Link>
        </div>

        {/* All 4 Live Studios */}
        <div>
          <h2 className="mb-3 text-sm font-semibold text-[var(--kivo-text)]">All 4 Live Studios</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { name: "Kivo Learn", href: "/learn", desc: "Topic maps, hint-first tutor, practice & spaced review.", icon: BookOpen, color: "#31b58d", tone: "learn" as const },
              { name: "Kivo Research", href: "/research", desc: "Evidence matrices, contradictions & cited synthesis.", icon: Compass, color: "#a6e9d2", tone: "research" as const },
              { name: "Kivo Insight", href: "/insight", desc: "Deterministic CSV audits, outliers & completeness bars.", icon: LineChart, color: "#d5f477", tone: "insight" as const },
              { name: "Kivo Case", href: "/case", desc: "Issue trees, Best/Base/Worst EV math & decision memos.", icon: Briefcase, color: "#6dceaa", tone: "case" as const },
            ].map((s) => {
              const Icon = s.icon;
              return (
                <Link key={s.href} href={s.href} className="kivo-card p-5 hover:border-[var(--kivo-teal-bright)] transition-colors flex flex-col">
                  <div className="flex items-center justify-between gap-2">
                    <Icon className="h-5 w-5" style={{ color: s.color }} aria-hidden="true" />
                    <Badge tone={s.tone}>Live</Badge>
                  </div>
                  <h3 className="mt-3 text-base font-semibold">{s.name}</h3>
                  <p className="mt-1 flex-1 text-xs leading-relaxed text-[var(--kivo-text-secondary)]">{s.desc}</p>
                  <span className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-[#73d7b5]">
                    Open <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </span>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Platform status summary */}
        <Card className="p-5">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#31b58d]" aria-hidden="true" />
            <div className="text-sm text-[var(--kivo-text-secondary)]">
              <p className="font-semibold text-[var(--kivo-text)]">Connected end to end</p>
              <p className="mt-1">
                Workspaces, Knowledge Vault (with RapidOCR), Evidence Intelligence, Learn,
                Research, Insight, Case, Privacy, Terms, and Settings are all active and wired to
                the live API.
              </p>
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
