"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  FolderKanban,
  Library,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Card, EmptyState, StatusBadge } from "@/components/ui/primitives";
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
      subtitle="Learn. Discover. Understand. — Release 1 workspace overview"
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
                  API offline (start FastAPI on :8000)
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

        {/* Honest empty states until user signs in */}
        <div className="grid gap-4 lg:grid-cols-2">
          <EmptyState
            icon={<Clock className="h-5 w-5" />}
            title="No due reviews yet"
            description="Create a workspace, add a subject, and complete your first practice attempt inside Kivo Learn to build a personalized UTC spaced-review queue."
            action={
              <Link
                href="/learn"
                className="inline-flex items-center gap-1.5 rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]"
              >
                Open Learn Studio
              </Link>
            }
          />
          <EmptyState
            icon={<Upload className="h-5 w-5" />}
            title="Your Knowledge Vault is ready"
            description="Upload up to 50 files per workspace (PDF, DOCX, PPTX · 25 MB max). Every answer stays grounded in your authorized sources."
            action={
              <Link
                href="/vault"
                className="inline-flex items-center gap-1.5 rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface)] px-4 py-2 text-sm font-medium text-[var(--kivo-text)]"
              >
                Go to Knowledge Vault
              </Link>
            }
          />
        </div>

        {/* Release 1 scope note */}
        <Card className="p-5">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#31b58d]" aria-hidden="true" />
            <div className="text-sm text-[var(--kivo-text-secondary)]">
              <p className="font-semibold text-[var(--kivo-text)]">Release 1 honest scope</p>
              <p className="mt-1">
                Kivo Learn, Workspaces, Knowledge Vault, Evidence Resolution, and Privacy Settings
                are active Release 1 surfaces. Research, Insight, and Case remain staged until
                post-pilot release gates are met.
              </p>
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
