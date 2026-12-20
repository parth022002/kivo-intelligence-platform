import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Briefcase,
  Calculator,
  CheckCircle2,
  Compass,
  Cpu,
  Database,
  FileCheck2,
  GitBranch,
  LineChart,
  Lock,
  ScanText,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { HeroAmbientCanvas } from "@/components/brand/hero-ambient-canvas";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

const studios = [
  {
    name: "Kivo Learn",
    desc: "Turn lecture PDFs, DOCX, and PPTX into structured, evidence-backed mastery workflows.",
    href: "/learn",
    icon: BookOpen,
    accent: "#31b58d",
    features: [
      "Editable topic maps & diagnostic baseline",
      "LangGraph hint-first tutor with [S1] citations",
      "Mastery gate & UTC spaced-review queue",
    ],
  },
  {
    name: "Kivo Research",
    desc: "Compare uploaded sources rigorously with contradiction checks and traceable claims.",
    href: "/research",
    icon: Compass,
    accent: "#a6e9d2",
    features: [
      "Agreement vs contradiction synthesis",
      "Structured Evidence Matrix with caveats",
      "Claim & ClaimEvidence lineage in Postgres",
    ],
  },
  {
    name: "Kivo Insight",
    desc: "Deterministic CSV auditing with transparent stats — zero hallucinated metrics.",
    href: "/insight",
    icon: LineChart,
    accent: "#d5f477",
    features: [
      "Missingness, duplicate rows & type drift",
      "Min / median / mean / max & |z| > 3 outliers",
      "AI audit summary grounded in exact stats",
    ],
  },
  {
    name: "Kivo Case",
    desc: "Separate source facts, assumptions, and scenario math in reviewable decision memos.",
    href: "/case",
    icon: Briefcase,
    accent: "#6dceaa",
    features: [
      "Best / Base / Worst expected-value math",
      "Editable issue trees & blind-spot analysis",
      "Evidence-linked draft recommendations",
    ],
  },
];

const ragPipeline = [
  {
    title: "Ingest & OCR",
    desc: "PDF, DOCX, PPTX, and CSV validated by signature & macro checks, stored privately in Cloudflare R2. Scanned PDFs run local RapidOCR automatically.",
    icon: ScanText,
    color: "#31b58d",
  },
  {
    title: "BM25 + RRF Search",
    desc: "Multi-query Okapi BM25 scoring with stopword filtering and Reciprocal Rank Fusion retrieves only authorized workspace passages.",
    icon: Search,
    color: "#a6e9d2",
  },
  {
    title: "CRAG Self-Retry",
    desc: "Cyclic LangGraph state machine grades retrieval relevance. Weak matches automatically rewrite broader queries and retry before answering.",
    icon: GitBranch,
    color: "#d5f477",
  },
  {
    title: "Verify & Cite",
    desc: "Server-issued [S1] Citation Resolver links every claim to its exact page or slide and strips any unsupported or fabricated tag.",
    icon: FileCheck2,
    color: "#6dceaa",
  },
];

const stackGroups = [
  {
    label: "Frontend",
    items: "Next.js 15 · React 19 · TypeScript · Tailwind v4 · Three.js · Vercel",
  },
  {
    label: "Backend & AI",
    items: "FastAPI · LangGraph · LangChain · Groq & OpenRouter · SSE Streaming · Render",
  },
  {
    label: "Data & Storage",
    items: "Neon PostgreSQL 18 · pgvector · Neon Realtime · Cloudflare R2 · Upstash Redis",
  },
  {
    label: "Security & Safety",
    items: "FORCE RLS (NOBYPASSRLS role) · ClamAV TCP Scanner · AST-Safe Calc · Redacted Logs",
  },
];

const agentPreviewSteps = [
  { label: "plan_and_rewrite", detail: "Decomposed into 2 BM25 sub-queries", ms: "14 ms", color: "#a6e9d2" },
  { label: "search_vault", detail: "BM25 + RRF fused 6 ranked passages", ms: "42 ms", color: "#31b58d" },
  { label: "grade_evidence", detail: "CRAG grade: STRONG (0.78 overlap)", ms: "1 ms", color: "#d5f477" },
  { label: "safe_calculate", detail: "AST eval: 150000 × 1.12³ = 210,739.2", ms: "1 ms", color: "#6dceaa" },
  { label: "citation_verifier", detail: "Verified [S1] · 0 invalid tags stripped", ms: "2 ms", color: "#c7ea63" },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white flex flex-col">
      {/* Slim sticky header */}
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#14263b]/85 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1160px] items-center justify-between px-5">
          <Link href="/" aria-label="Kivo Intelligence Platform">
            <KivoLogoLockup variant="on-dark" showDescriptor={false} />
          </Link>
          <nav
            className="hidden items-center gap-6 text-[13px] font-medium text-[#b5c6d6] md:flex"
            aria-label="Primary"
          >
            <a href="#studios" className="hover:text-white transition-colors">Studios</a>
            <a href="#agentic-rag" className="hover:text-white transition-colors">Agentic RAG</a>
            <a href="#architecture" className="hover:text-white transition-colors">Architecture</a>
            <Link href="/security" className="hover:text-white transition-colors">Security</Link>
            <Link href="/contact" className="hover:text-white transition-colors">Contact</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/assistant"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-[8px] border border-white/15 px-3 py-1.5 text-[13px] font-medium text-[#d8e3ed] hover:bg-white/[0.06] transition-colors"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
              AI Copilot
            </Link>
            <Link
              href="/app"
              className="inline-flex items-center gap-1.5 rounded-[8px] bg-[#31b58d] px-3.5 py-1.5 text-[13px] font-semibold text-[#0b231d] hover:bg-[#3dc49b] transition-colors"
            >
              Open app
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Balanced 2-column hero — zero empty right side */}
        <section className="relative overflow-hidden border-b border-white/10">
          <HeroAmbientCanvas />
          <div className="relative z-10 mx-auto max-w-[1160px] px-5 py-14 lg:py-20">
            <div className="grid items-center gap-10 lg:grid-cols-[1.08fr_0.92fr]">
              {/* Left: Value proposition & CTAs */}
              <div className="kivo-enter">
                <h1 className="text-4xl font-semibold tracking-[-0.03em] text-white sm:text-[52px] sm:leading-[1.07] text-balance">
                  Learn. Discover. Understand.
                </h1>
                <p className="mt-4 max-w-[52ch] text-base leading-relaxed text-[#b5c6d6]">
                  An evidence-first AI intelligence platform combining four connected studios with a
                  self-correcting Agentic RAG copilot grounded strictly in your private documents.
                </p>

                <div className="mt-7 flex flex-wrap items-center gap-3">
                  <Link
                    href="/app"
                    className="inline-flex items-center gap-2 rounded-[9px] bg-[#31b58d] px-5 py-2.5 text-sm font-semibold text-[#0b231d] hover:bg-[#3dc49b] transition-colors"
                  >
                    Open workspace
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                  <Link
                    href="/assistant"
                    className="inline-flex items-center gap-2 rounded-[9px] border border-white/15 bg-white/[0.04] px-5 py-2.5 text-sm font-medium text-white hover:bg-white/[0.08] transition-colors"
                  >
                    <Sparkles className="h-4 w-4 text-[#c7ea63]" aria-hidden="true" />
                    Launch Agentic AI
                  </Link>
                  <Link
                    href="/contact"
                    className="px-2 py-2 text-sm font-medium text-[#9fb3c6] hover:text-white transition-colors"
                  >
                    Send feedback →
                  </Link>
                </div>

                {/* Real verified capability summary row */}
                <dl className="mt-9 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-white/10 pt-6 sm:grid-cols-4">
                  {[
                    { value: "4", label: "Live Studios" },
                    { value: "32", label: "RLS DB Tables" },
                    { value: "4", label: "File Formats" },
                    { value: "0", label: "Sign-up Needed" },
                  ].map((stat) => (
                    <div key={stat.label}>
                      <dt className="text-[11px] text-[#8fa4b8]">{stat.label}</dt>
                      <dd className="mt-0.5 text-xl font-semibold tabular-nums text-white">
                        {stat.value}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>

              {/* Right: Live Architecture / Agentic RAG Snapshot Panel */}
              <div className="kivo-stagger-2 rounded-[14px] border border-white/15 bg-[#102033]/95 overflow-hidden">
                <div className="flex items-center justify-between border-b border-white/10 bg-[#153d33]/55 px-4 py-2.5">
                  <div className="flex items-center gap-2 text-xs font-medium text-white">
                    <span className="kivo-pulse-dot inline-block h-2 w-2 rounded-full bg-[#c7ea63]" />
                    <span>Kivo Agentic RAG Trace</span>
                  </div>
                  <span className="text-[11px] text-[#a6e9d2]">Illustrative preview</span>
                </div>

                <div className="p-4 space-y-4">
                  <div className="rounded-[9px] border border-white/10 bg-[#14263b] px-3.5 py-2.5 text-xs text-[#d8e3ed]">
                    “Summarize NPV from my uploaded PDF and calculate 150,000 × 1.12³.”
                  </div>

                  <ol className="space-y-2">
                    {agentPreviewSteps.map((s) => (
                      <li
                        key={s.label}
                        className="flex items-center justify-between gap-3 rounded-[8px] border border-white/[0.06] bg-white/[0.025] px-3 py-2 text-[11px]"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span
                            className="h-1.5 w-1.5 rounded-full shrink-0"
                            style={{ backgroundColor: s.color }}
                          />
                          <code className="shrink-0 font-medium text-white">{s.label}</code>
                          <span className="truncate text-[#93a7ba]">{s.detail}</span>
                        </div>
                        <span className="shrink-0 tabular-nums text-[#738a9f]">{s.ms}</span>
                      </li>
                    ))}
                  </ol>

                  <div className="rounded-[9px] border border-[#31b58d]/35 bg-[#153d33]/35 p-3.5 text-xs leading-relaxed text-[#d8e3ed]">
                    <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-[#73d7b5]">
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Directly Supported · 100% Grounded</span>
                    </div>
                    <p>
                      NPV discounts future cash inflows minus initial investment{" "}
                      <span className="rounded bg-[#31b58d]/25 px-1.5 py-0.5 font-mono text-[10px] text-[#a6e9d2]">
                        [S1 · p. 1]
                      </span>
                      . Compounded value equals <strong className="text-[#d5f477]">210,739.2</strong>{" "}
                      via AST-safe calc.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Four Live Studios — rich hairline 2x2 grid */}
        <section id="studios" className="mx-auto max-w-[1160px] px-5 py-16">
          <div className="flex flex-col justify-between gap-3 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
            <div>
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                Four connected studios
              </h2>
              <p className="mt-1 text-sm text-[#9fb3c6]">
                Every studio shares one private Knowledge Vault, Citation Resolver, and workspace core.
              </p>
            </div>
            <Link
              href="/vault"
              className="text-[13px] font-medium text-[#73d7b5] hover:text-white transition-colors whitespace-nowrap"
            >
              Open Knowledge Vault →
            </Link>
          </div>

          <div className="grid sm:grid-cols-2 border-b border-white/10 divide-y divide-white/10 sm:divide-y-0">
            {studios.map((s, idx) => {
              const Icon = s.icon;
              return (
                <Link
                  key={s.name}
                  href={s.href}
                  className={`group flex flex-col justify-between gap-5 py-8 sm:px-6 transition-colors hover:bg-white/[0.025] ${
                    idx % 2 === 0 ? "sm:pl-0 sm:border-r sm:border-white/10" : "sm:pr-0"
                  } ${idx >= 2 ? "sm:border-t sm:border-white/10" : ""}`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <span
                          className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] border border-white/10 bg-[#102033]"
                          style={{ color: s.accent }}
                        >
                          <Icon className="h-4 w-4" aria-hidden="true" />
                        </span>
                        <h3 className="text-lg font-semibold text-white">{s.name}</h3>
                      </div>
                      <ArrowUpRight
                        className="h-4 w-4 text-[#738a9f] group-hover:text-white group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform"
                        aria-hidden="true"
                      />
                    </div>
                    <p className="mt-3 text-sm leading-relaxed text-[#b5c6d6]">{s.desc}</p>
                    <ul className="mt-4 space-y-1.5 text-xs text-[#93a7ba]">
                      {s.features.map((f) => (
                        <li key={f} className="flex items-center gap-2">
                          <span
                            className="h-1 w-1 rounded-full shrink-0"
                            style={{ backgroundColor: s.accent }}
                          />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        {/* Agentic RAG Pipeline */}
        <section id="agentic-rag" className="border-y border-white/10 bg-[#102033]">
          <div className="mx-auto max-w-[1160px] px-5 py-16">
            <div className="max-w-2xl">
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                How Kivo Agentic RAG stays accurate
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#9fb3c6]">
                Instead of a single-shot prompt, every query runs through a cyclic LangGraph
                workflow with live Server-Sent Events streaming so you inspect every decision.
              </p>
            </div>

            <div className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
              {ragPipeline.map((step) => {
                const Icon = step.icon;
                return (
                  <div key={step.title}>
                    <Icon className="h-5 w-5" style={{ color: step.color }} aria-hidden="true" />
                    <h3 className="mt-3.5 text-sm font-semibold text-white">{step.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#9fb3c6]">{step.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Engineering Stack & Security */}
        <section id="architecture" className="mx-auto max-w-[1160px] px-5 py-16">
          <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] items-start">
            <div>
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                Engineered for real reliability
              </h2>
              <p className="mt-2.5 text-sm leading-relaxed text-[#9fb3c6]">
                Built as a modular monorepo with strict tenant isolation, safe AST math, local
                open-source OCR, ClamAV scanning support, and redacted observability.
              </p>
              <div className="mt-6 flex flex-wrap gap-5 text-xs font-medium text-[#73d7b5]">
                <Link href="/security" className="inline-flex items-center gap-1.5 hover:text-white">
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                  Security overview
                </Link>
                <a
                  href="https://github.com/parth022002/kivo-intelligence-platform"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 hover:text-white"
                >
                  <Cpu className="h-4 w-4" aria-hidden="true" />
                  GitHub repository
                </a>
              </div>
              <div className="mt-6 flex flex-wrap gap-2 text-[11px] text-[#b5c6d6]">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                  <Lock className="h-3 w-3 text-[#73d7b5]" /> Private R2 Storage
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                  <Database className="h-3 w-3 text-[#a6e9d2]" /> FORCE RLS Enforced
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                  <Calculator className="h-3 w-3 text-[#d5f477]" /> AST-Safe Tools
                </span>
              </div>
            </div>

            <dl className="divide-y divide-white/10 border-y border-white/10">
              {stackGroups.map((g) => (
                <div key={g.label} className="grid gap-1 py-4 sm:grid-cols-[150px_1fr] sm:items-center">
                  <dt className="text-xs font-medium text-[#8fa4b8]">{g.label}</dt>
                  <dd className="text-sm text-[#e4ecf3]">{g.items}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* Closing CTA */}
        <section className="border-t border-white/10 bg-[#102033]/60">
          <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-6 px-5 py-14 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-xl font-semibold tracking-[-0.02em] text-white sm:text-2xl">
                Ready to explore KIVO?
              </h2>
              <p className="mt-1 text-sm text-[#9fb3c6]">
                No sign-up wall in POC mode — upload a document or click Ask Kivo AI in the corner.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/app"
                className="inline-flex items-center gap-2 rounded-[9px] bg-[#31b58d] px-5 py-2.5 text-sm font-semibold text-[#0b231d] hover:bg-[#3dc49b] transition-colors"
              >
                Open workspace
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/contact"
                className="inline-flex items-center gap-2 rounded-[9px] border border-white/15 px-5 py-2.5 text-sm font-medium text-white hover:bg-white/[0.06] transition-colors"
              >
                Share feedback
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Clean single-row footer */}
      <footer className="border-t border-white/10 bg-[#102033]">
        <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-4 px-5 py-7 text-xs text-[#93a7ba] sm:flex-row sm:items-center">
          <p>
            © 2026 KIVO Intelligence Platform · Developed by{" "}
            <strong className="font-medium text-[#d8e3ed]">Parth Ahuja</strong>. All rights reserved.
          </p>
          <div className="flex flex-wrap gap-5 text-[#b5c6d6]">
            <Link href="/assistant" className="hover:text-white transition-colors">Agentic AI</Link>
            <Link href="/contact" className="hover:text-white transition-colors">Contact</Link>
            <Link href="/security" className="hover:text-white transition-colors">Security</Link>
            <Link href="/privacy" className="hover:text-white transition-colors">Privacy</Link>
            <Link href="/terms" className="hover:text-white transition-colors">Terms</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
