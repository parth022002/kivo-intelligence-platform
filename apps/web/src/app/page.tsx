import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Briefcase,
  Compass,
  Database,
  FileCheck2,
  LineChart,
  Lock,
  Sparkles,
} from "lucide-react";
import { HeroAmbientCanvas } from "@/components/brand/hero-ambient-canvas";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

const studios = [
  {
    name: "Learn",
    desc: "Topic maps, hint-first tutoring, practice questions, and spaced review.",
    href: "/learn",
    icon: BookOpen,
    accent: "#31b58d",
  },
  {
    name: "Research",
    desc: "Evidence matrices, agreement vs contradiction checks, and cited synthesis.",
    href: "/research",
    icon: Compass,
    accent: "#a6e9d2",
  },
  {
    name: "Insight",
    desc: "Deterministic CSV audits, missingness, duplicates, and outlier checks.",
    href: "/insight",
    icon: LineChart,
    accent: "#d5f477",
  },
  {
    name: "Case",
    desc: "Issue trees, Best/Base/Worst scenario math, and decision memos.",
    href: "/case",
    icon: Briefcase,
    accent: "#6dceaa",
  },
];

const pillars = [
  {
    title: "Private Knowledge Vault",
    desc: "PDF, DOCX, PPTX, and CSV stored privately in R2 with SHA-256 checks and local RapidOCR.",
    icon: Database,
  },
  {
    title: "Verified Citations",
    desc: "Server-issued [S1] tags resolve to exact pages or slides — unsupported tags are stripped.",
    icon: FileCheck2,
  },
  {
    title: "Isolated by Design",
    desc: "PostgreSQL FORCE RLS with a least-privilege NOBYPASSRLS runtime role and redacted logs.",
    icon: Lock,
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white flex flex-col">
      {/* Slim Linear-style top bar */}
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#14263b]/85 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1080px] items-center justify-between px-5">
          <Link href="/" aria-label="Kivo Intelligence Platform">
            <KivoLogoLockup variant="on-dark" showDescriptor={false} />
          </Link>
          <nav
            className="hidden items-center gap-6 text-[13px] font-medium text-[#b5c6d6] md:flex"
            aria-label="Primary"
          >
            <a href="#studios" className="hover:text-white transition-colors">
              Studios
            </a>
            <Link href="/assistant" className="hover:text-white transition-colors">
              Agentic AI
            </Link>
            <Link href="/security" className="hover:text-white transition-colors">
              Security
            </Link>
            <Link href="/contact" className="hover:text-white transition-colors">
              Contact
            </Link>
          </nav>
          <Link
            href="/app"
            className="inline-flex items-center gap-1.5 rounded-[8px] bg-[#31b58d] px-3.5 py-1.5 text-[13px] font-semibold text-[#0b231d] hover:bg-[#3dc49b] transition-colors"
          >
            Open app
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </header>

      <main className="flex-1">
        {/* Minimal centered hero */}
        <section className="relative overflow-hidden">
          <HeroAmbientCanvas />
          <div className="relative z-10 mx-auto max-w-[1080px] px-5 pb-20 pt-24 sm:pt-32">
            <div className="kivo-enter max-w-[680px]">
              <h1 className="text-4xl font-semibold tracking-[-0.03em] text-white sm:text-[56px] sm:leading-[1.06] text-balance">
                Learn. Discover. Understand.
              </h1>
              <p className="mt-5 max-w-[54ch] text-base leading-relaxed text-[#b5c6d6] sm:text-lg">
                A quiet, evidence-backed workspace combining four studios and a self-correcting
                Agentic RAG copilot grounded strictly in your private documents.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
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
                  Try Agentic AI
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Crisp hairline 2x2 studio grid (zero nested card clutter) */}
        <section id="studios" className="mx-auto max-w-[1080px] px-5 py-16">
          <div className="flex items-end justify-between gap-4 pb-6 border-b border-white/10">
            <h2 className="text-xl font-semibold tracking-[-0.02em] text-white sm:text-2xl">
              Four focused studios
            </h2>
            <Link
              href="/vault"
              className="text-[13px] font-medium text-[#73d7b5] hover:text-white transition-colors whitespace-nowrap"
            >
              Open Vault →
            </Link>
          </div>

          <div className="grid sm:grid-cols-2 border-b border-white/10 divide-y divide-white/10 sm:divide-y-0">
            {studios.map((s, idx) => {
              const Icon = s.icon;
              return (
                <Link
                  key={s.name}
                  href={s.href}
                  className={`kivo-stagger-${idx + 1} group flex items-start justify-between gap-5 py-8 sm:px-6 transition-colors hover:bg-white/[0.025] ${
                    idx % 2 === 0 ? "sm:pl-0 sm:border-r sm:border-white/10" : "sm:pr-0"
                  } ${idx >= 2 ? "sm:border-t sm:border-white/10" : ""}`}
                >
                  <div className="flex items-start gap-4">
                    <Icon
                      className="mt-1 h-5 w-5 shrink-0"
                      style={{ color: s.accent }}
                      aria-hidden="true"
                    />
                    <div>
                      <h3 className="text-base font-semibold text-white">{s.name}</h3>
                      <p className="mt-1.5 max-w-[40ch] text-sm leading-relaxed text-[#9fb3c6]">
                        {s.desc}
                      </p>
                    </div>
                  </div>
                  <ArrowUpRight
                    className="mt-1 h-4 w-4 shrink-0 text-[#738a9f] group-hover:text-white group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform"
                    aria-hidden="true"
                  />
                </Link>
              );
            })}
          </div>
        </section>

        {/* Open-canvas 3-column foundation strip (no box borders) */}
        <section className="mx-auto max-w-[1080px] px-5 py-16 pb-24">
          <div className="grid gap-10 md:grid-cols-3">
            {pillars.map((p) => {
              const Icon = p.icon;
              return (
                <div key={p.title}>
                  <Icon className="h-5 w-5 text-[#73d7b5]" aria-hidden="true" />
                  <h3 className="mt-4 text-sm font-semibold text-white">{p.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#9fb3c6]">{p.desc}</p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      {/* Ultra-clean single-row footer */}
      <footer className="border-t border-white/10 bg-[#102033]">
        <div className="mx-auto flex max-w-[1080px] flex-col items-start justify-between gap-4 px-5 py-7 text-xs text-[#93a7ba] sm:flex-row sm:items-center">
          <p>
            © 2026 KIVO Intelligence Platform · Developed by{" "}
            <strong className="font-medium text-[#d8e3ed]">Parth Ahuja</strong>. All rights reserved.
          </p>
          <div className="flex flex-wrap gap-5 text-[#b5c6d6]">
            <Link href="/assistant" className="hover:text-white transition-colors">
              Agentic AI
            </Link>
            <Link href="/contact" className="hover:text-white transition-colors">
              Contact
            </Link>
            <Link href="/security" className="hover:text-white transition-colors">
              Security
            </Link>
            <Link href="/privacy" className="hover:text-white transition-colors">
              Privacy
            </Link>
            <Link href="/terms" className="hover:text-white transition-colors">
              Terms
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
