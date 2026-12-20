import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Compass,
  Database,
  FileSearch,
  Layers,
  LineChart,
  Lock,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { HeroAmbientCanvas } from "@/components/brand/hero-ambient-canvas";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";
import { Badge } from "@/components/ui/primitives";

const studios = [
  {
    name: "Kivo Learn",
    shortLabel: "Live",
    active: true,
    tone: "learn" as const,
    accent: "#31b58d",
    description:
      "Turn lecture PDFs, DOCX, and PPTX into editable topic maps, hint-first tutoring, validated practice, and spaced review.",
    icon: BookOpen,
    href: "/learn",
  },
  {
    name: "Kivo Research",
    shortLabel: "Live",
    active: true,
    tone: "research" as const,
    accent: "#a6e9d2",
    description:
      "Structured research briefs, agreement vs contradiction checks, evidence matrices, and verified cited synthesis.",
    icon: Compass,
    href: "/research",
  },
  {
    name: "Kivo Insight",
    shortLabel: "Live",
    active: true,
    tone: "insight" as const,
    accent: "#d5f477",
    description:
      "Deterministic CSV profiling, missingness & duplicate audits, outlier checks, visual completeness bars, and AI summaries.",
    icon: LineChart,
    href: "/insight",
  },
  {
    name: "Kivo Case",
    shortLabel: "Live",
    active: true,
    tone: "case" as const,
    accent: "#6dceaa",
    description:
      "Fact-vs-assumption tagging, issue trees, framework rationales, Best/Base/Worst scenario EV math, and decision memos.",
    icon: Briefcase,
    href: "/case",
  },
];

const workflowSteps = [
  { step: "01", title: "Bring your sources", desc: "Upload PDF, DOCX, or PPTX securely into a private workspace with format & signature validation." },
  { step: "02", title: "Structure knowledge", desc: "Extract page- and slide-addressed segments into an editable topic map with clear provenance." },
  { step: "03", title: "Learn with evidence", desc: "Study with a hint-first AI tutor grounded strictly in your sources — every citation opens the exact passage." },
  { step: "04", title: "Practice & retain", desc: "Answer validated questions, track misconceptions, and revisit due topics on a transparent spaced schedule." },
];

const foundations = [
  {
    title: "Knowledge Vault",
    desc: "Immutable originals in private storage, SHA-256 integrity checks, coordinate-preserving segments, and workspace-scoped search.",
    icon: Database,
  },
  {
    title: "Evidence Intelligence",
    desc: "Server-issued citation resolution distinguishes direct source support, inferences, assumptions, and conflicts.",
    icon: FileSearch,
  },
  {
    title: "Security & Control",
    desc: "Backend RBAC, PostgreSQL Row-Level Security, redacted logs, prompt-injection boundaries, and full deletion lineage.",
    icon: ShieldCheck,
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-[#3a5068]/70 bg-[#14263b]/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between px-4 lg:px-6">
          <Link href="/" aria-label="Kivo Intelligence Platform">
            <KivoLogoLockup variant="on-dark" />
          </Link>
          <nav className="hidden items-center gap-7 text-sm font-medium text-[#c1cfdc] md:flex" aria-label="Primary">
            <a href="#studios" className="hover:text-white transition-colors">Studios</a>
            <Link href="/assistant" className="hover:text-[#c7ea63] transition-colors">Agentic AI</Link>
            <a href="#workflow" className="hover:text-white transition-colors">How it works</a>
            <a href="#foundation" className="hover:text-white transition-colors">Foundation</a>
            <Link href="/security" className="hover:text-white transition-colors">Trust & privacy</Link>
            <Link href="/contact" className="hover:text-white transition-colors">Contact</Link>
          </nav>
          <div className="flex items-center gap-3">
            <Badge tone="neutral" className="hidden sm:inline-flex">POC Mode</Badge>
            <Link
              href="/app"
              className="inline-flex items-center gap-1.5 rounded-[10px] bg-[#31b58d] px-4 py-2 text-sm font-semibold text-[#0f2922] hover:bg-[#3dc49b] transition-colors"
            >
              Open workspace
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero — faithful to supplied dark navy concept + selective Three.js ambient field */}
      <section className="relative overflow-hidden border-b border-[#3a5068]/50">
        <HeroAmbientCanvas />
        <div className="relative z-10 mx-auto max-w-[1200px] px-4 py-16 lg:px-6 lg:py-24">
          <div className="kivo-enter mx-auto max-w-3xl text-center">
            <Badge tone="learn" className="mb-5">
              <Sparkles className="h-3 w-3" aria-hidden="true" />
              All 4 Studios Live · Learn · Research · Insight · Case
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-[52px] lg:leading-[1.1]">
              Learn. Discover. Understand.
            </h1>
            <p className="mt-4 text-lg text-[#c1cfdc] sm:text-xl">
              One platform. Endless possibilities.
            </p>
            <p className="mx-auto mt-5 max-w-2xl text-sm leading-relaxed text-[#93a7ba] sm:text-base">
              Bring your documents into a private, evidence-backed workspace. Kivo transforms course
              materials into structured topic maps, guided tutoring, practice, and verifiable
              understanding — without losing control of your sources.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <Link
                href="/assistant"
                className="inline-flex items-center gap-2 rounded-[10px] bg-[#31b58d] px-5 py-2.5 text-sm font-semibold text-[#0f2922] hover:bg-[#3dc49b] transition-colors"
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Launch Agentic AI Copilot
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/learn"
                className="inline-flex items-center gap-2 rounded-[10px] border border-[#526477] bg-[#263b52]/70 px-5 py-2.5 text-sm font-medium text-white hover:bg-[#2d4560] transition-colors"
              >
                Open Learn Studio
              </Link>
            </div>
          </div>

          {/* Four studio cards with purposeful staggered arrival & subtle hover lift */}
          <div id="studios" className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {studios.map((s, idx) => {
              const Icon = s.icon;
              return (
                <Link
                  key={s.name}
                  href={s.href}
                  className={`kivo-card-interactive kivo-stagger-${idx + 1} group flex flex-col rounded-[12px] border p-5 border-[#31b58d]/50 bg-[#263b52] hover:bg-[#2d4560]`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] bg-[#14263b] border border-[#3a5068]"
                      style={{ color: s.accent }}
                    >
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                    <Badge tone={s.tone}>{s.shortLabel}</Badge>
                  </div>
                  <h2 className="mt-4 text-base font-semibold text-white">{s.name}</h2>
                  <p className="mt-2 flex-1 text-sm leading-relaxed text-[#c1cfdc]">
                    {s.description}
                  </p>
                  <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-[#73d7b5] group-hover:translate-x-0.5 transition-transform">
                    Open studio
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </span>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* Connected Workflow */}
      <section id="workflow" className="mx-auto max-w-[1200px] px-4 py-16 lg:px-6 lg:py-20">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#73d7b5]">
            Connected workflow
          </p>
          <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">
            From raw course material to measurable understanding
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-[#c1cfdc] sm:text-base">
            Every output preserves its link back to the original page or slide. Kivo teaches before
            telling by default, and stays honest when source evidence is insufficient.
          </p>
        </div>

        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {workflowSteps.map((w) => (
            <div
              key={w.step}
              className="rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-5"
            >
              <span className="text-xs font-bold tracking-[0.14em] text-[#c7ea63]">
                {w.step}
              </span>
              <h3 className="mt-3 text-base font-semibold text-white">{w.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#c1cfdc]">{w.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Shared Foundation */}
      <section id="foundation" className="border-y border-[#3a5068]/60 bg-[#102033]">
        <div className="mx-auto max-w-[1200px] px-4 py-16 lg:px-6 lg:py-20">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#73d7b5]">
                Shared intelligence foundation
              </p>
              <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">
                One workspace core powering every studio
              </h2>
            </div>
            <Link
              href="/security"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#73d7b5] hover:underline"
            >
              <Lock className="h-4 w-4" aria-hidden="true" />
              Read security & privacy standard
            </Link>
          </div>

          <div className="mt-10 grid gap-5 md:grid-cols-3">
            {foundations.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-[12px] border border-[#3a5068] bg-[#263b52] p-6"
                >
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-[10px] bg-[#153d33] text-[#73d7b5]">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <h3 className="mt-4 text-lg font-semibold text-white">{f.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#c1cfdc]">{f.desc}</p>
                </div>
              );
            })}
          </div>

          <div className="mt-10 grid gap-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              "Private object storage by default",
              "Server-issued citation verification",
              "No training on private user uploads",
              "Full export & lineage-aware deletion",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2 text-sm text-[#c1cfdc]">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#31b58d]" aria-hidden="true" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#3a5068]/60 bg-[#102033]">
        <div className="mx-auto max-w-[1200px] px-4 py-10 lg:px-6">
          <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
            <div className="flex items-center gap-4">
              <KivoLogoLockup variant="on-dark" showDescriptor={false} compact />
              <div className="text-xs text-[#93a7ba]">
                <p className="font-medium text-[#c1cfdc]">
                  © 2026 Kivo Intelligence Platform · Developed by{" "}
                  <strong className="text-white">Parth Ahuja</strong>. All rights reserved.
                </p>
                <p className="mt-0.5 flex items-center gap-1.5">
                  <Layers className="h-3.5 w-3.5 text-[#31b58d]" aria-hidden="true" />
                  Learn. Discover. Understand.
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-5 text-xs text-[#c1cfdc]">
              <Link href="/assistant" className="hover:text-[#c7ea63]">Agentic AI</Link>
              <Link href="/learn" className="hover:text-white">Learn Studio</Link>
              <Link href="/vault" className="hover:text-white">Knowledge Vault</Link>
              <Link href="/contact" className="hover:text-white">Contact</Link>
              <Link href="/security" className="hover:text-white">Security</Link>
              <Link href="/privacy" className="hover:text-white">Privacy</Link>
              <Link href="/terms" className="hover:text-white">Terms</Link>
              <Link href="/settings" className="hover:text-white">Settings</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
