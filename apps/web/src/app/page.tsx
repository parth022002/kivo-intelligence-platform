import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Compass,
  FlaskConical,
  GraduationCap,
  LineChart,
  Lightbulb,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { HeroAmbientCanvas } from "@/components/brand/hero-ambient-canvas";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

const studios = [
  {
    name: "Kivo Learn",
    desc: "Study smarter and actually remember what you read — from exam prep to deep mastery.",
    href: "/learn",
    icon: BookOpen,
    accent: "#31b58d",
    features: [
      "Turns PDFs, docs & slides into clear topic maps",
      "AI tutor that guides with hints before telling",
      "Practice questions & smart revision reminders",
    ],
  },
  {
    name: "Kivo Research",
    desc: "Compare readings side by side, uncover conflicts, and build trusted summaries faster.",
    href: "/research",
    icon: Compass,
    accent: "#a6e9d2",
    features: [
      "Separates where sources agree and disagree",
      "Side-by-side findings with honest caveats",
      "Every takeaway linked to its exact passage",
    ],
  },
  {
    name: "Kivo Insight",
    desc: "Understand any spreadsheet in seconds — spot data issues without complex formulas.",
    href: "/insight",
    icon: LineChart,
    accent: "#d5f477",
    features: [
      "Instant missing data & duplicate checks",
      "Clear min, median, max & unusual values",
      "Plain-English summary grounded in real numbers",
    ],
  },
  {
    name: "Kivo Case",
    desc: "Break down real-world decisions clearly with structured thinking and scenario math.",
    href: "/case",
    icon: Briefcase,
    accent: "#6dceaa",
    features: [
      "Compares Best, Base & Worst-case outcomes",
      "Keeps verified facts separate from assumptions",
      "Structured decision memos you stay in control of",
    ],
  },
];

const audiences = [
  {
    title: "Students",
    desc: "Turn dense lecture slides and textbooks into guided study sessions, practice checks, and confident exam readiness.",
    icon: GraduationCap,
    color: "#31b58d",
  },
  {
    title: "Professors & Educators",
    desc: "Encourage genuine critical thinking with hint-first guidance and transparent citations tied directly to course material.",
    icon: Users,
    color: "#a6e9d2",
  },
  {
    title: "Researchers & Analysts",
    desc: "Synthesize papers, audit CSV datasets, and verify every claim against its original page or slide in seconds.",
    icon: FlaskConical,
    color: "#d5f477",
  },
  {
    title: "Lifelong Learners",
    desc: "Organize books, reports, and personal notes inside one calm, private library built to grow with your curiosity.",
    icon: Lightbulb,
    color: "#6dceaa",
  },
];

const promises = [
  {
    label: "Proof with every answer",
    detail: "Click any citation to read the exact page or slide — never guess whether AI made something up.",
  },
  {
    label: "Your files stay private",
    detail: "Every workspace is strictly isolated and your documents are never used to train AI models.",
  },
  {
    label: "Teaches before telling",
    detail: "Built for real comprehension, giving thoughtful clues and guiding questions before direct answers.",
  },
  {
    label: "Works with everyday files",
    detail: "Upload PDFs (including scanned pages), Word documents, PowerPoint slides, and CSV spreadsheets.",
  },
];

const exampleSteps = [
  { label: "Searched your library", detail: "Matched Finance Ch. 4 notes", color: "#a6e9d2" },
  { label: "Verified exact page", detail: "Page 12 · Capital Budgeting", color: "#31b58d" },
  { label: "Checked understanding", detail: "Chose hint-first study mode", color: "#d5f477" },
  { label: "Confirmed accuracy", detail: "All claims linked to source", color: "#c7ea63" },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white flex flex-col">
      {/* Slim sticky navigation */}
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
            <a href="#who-its-for" className="hover:text-white transition-colors">Who it&apos;s for</a>
            <a href="#why-kivo" className="hover:text-white transition-colors">Why Kivo</a>
            <Link href="/security" className="hover:text-white transition-colors">Privacy & trust</Link>
            <Link href="/contact" className="hover:text-white transition-colors">Contact</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/assistant"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-[8px] border border-white/15 px-3 py-1.5 text-[13px] font-medium text-[#d8e3ed] hover:bg-white/[0.06] transition-colors"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
              Ask Kivo AI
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
        {/* Balanced 2-column hero — clear, human, inviting */}
        <section className="relative overflow-hidden border-b border-white/10">
          <HeroAmbientCanvas />
          <div className="relative z-10 mx-auto max-w-[1160px] px-5 py-14 lg:py-20">
            <div className="grid items-center gap-10 lg:grid-cols-[1.08fr_0.92fr]">
              <div className="kivo-enter">
                <h1 className="text-4xl font-semibold tracking-[-0.03em] text-white sm:text-[52px] sm:leading-[1.07] text-balance">
                  Learn. Discover. Understand.
                </h1>
                <p className="mt-4 max-w-[52ch] text-base leading-relaxed text-[#b5c6d6] sm:text-lg">
                  Turn your lectures, readings, papers, and spreadsheets into one calm workspace
                  where AI teaches with proof — every answer links right back to the exact page.
                </p>

                <div className="mt-7 flex flex-wrap items-center gap-3">
                  <Link
                    href="/app"
                    className="inline-flex items-center gap-2 rounded-[9px] bg-[#31b58d] px-5 py-2.5 text-sm font-semibold text-[#0b231d] hover:bg-[#3dc49b] transition-colors"
                  >
                    Start exploring free
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                  <Link
                    href="/assistant"
                    className="inline-flex items-center gap-2 rounded-[9px] border border-white/15 bg-white/[0.04] px-5 py-2.5 text-sm font-medium text-white hover:bg-white/[0.08] transition-colors"
                  >
                    <Sparkles className="h-4 w-4 text-[#c7ea63]" aria-hidden="true" />
                    Try Kivo AI
                  </Link>
                  <Link
                    href="/contact"
                    className="px-2 py-2 text-sm font-medium text-[#9fb3c6] hover:text-white transition-colors"
                  >
                    Share feedback →
                  </Link>
                </div>

                {/* Plain-English quick highlights */}
                <dl className="mt-9 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-white/10 pt-6 sm:grid-cols-4">
                  {[
                    { value: "4 Studios", label: "Learn to Case" },
                    { value: "Exact Page", label: "Source Citations" },
                    { value: "Any File", label: "PDF · Docs · Slides · CSV" },
                    { value: "No Sign-Up", label: "Try Instantly" },
                  ].map((item) => (
                    <div key={item.label}>
                      <dt className="text-[11px] text-[#8fa4b8]">{item.label}</dt>
                      <dd className="mt-0.5 text-base font-semibold text-white">{item.value}</dd>
                    </div>
                  ))}
                </dl>
              </div>

              {/* Right: Friendly study experience preview */}
              <div className="kivo-stagger-2 rounded-[14px] border border-white/15 bg-[#102033]/95 overflow-hidden">
                <div className="flex items-center justify-between border-b border-white/10 bg-[#153d33]/55 px-4 py-2.5">
                  <div className="flex items-center gap-2 text-xs font-medium text-white">
                    <span className="kivo-pulse-dot inline-block h-2 w-2 rounded-full bg-[#c7ea63]" />
                    <span>Kivo AI Study Assistant</span>
                  </div>
                  <span className="text-[11px] text-[#a6e9d2]">Example preview</span>
                </div>

                <div className="p-5 space-y-4">
                  <div className="rounded-[10px] border border-white/10 bg-[#14263b] px-4 py-3 text-xs leading-relaxed text-[#e4ecf3]">
                    “What does Net Present Value tell us, and when should a project be accepted?”
                  </div>

                  <ul className="space-y-2">
                    {exampleSteps.map((s) => (
                      <li
                        key={s.label}
                        className="flex items-center justify-between gap-3 rounded-[8px] border border-white/[0.06] bg-white/[0.025] px-3 py-2 text-xs"
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <span
                            className="h-1.5 w-1.5 rounded-full shrink-0"
                            style={{ backgroundColor: s.color }}
                          />
                          <span className="font-medium text-white shrink-0">{s.label}</span>
                        </div>
                        <span className="truncate text-[11px] text-[#93a7ba]">{s.detail}</span>
                      </li>
                    ))}
                  </ul>

                  <div className="rounded-[10px] border border-[#31b58d]/35 bg-[#153d33]/35 p-4 text-xs leading-relaxed text-[#e4ecf3]">
                    <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-[#73d7b5]">
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Grounded in your own notes</span>
                    </div>
                    <p>
                      NPV compares today&apos;s value of future cash inflows against the upfront
                      cost{" "}
                      <span className="rounded bg-[#31b58d]/25 px-1.5 py-0.5 text-[10px] font-medium text-[#a6e9d2]">
                        Finance Ch. 4 · p. 12
                      </span>
                      . Before we check the rule, what do you think a positive number means for
                      value created?
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Four studios focused on real outcomes */}
        <section id="studios" className="mx-auto max-w-[1160px] px-5 py-16">
          <div className="flex flex-col justify-between gap-3 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
            <div>
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                One workspace. Four ways to think better.
              </h2>
              <p className="mt-1 text-sm text-[#9fb3c6]">
                Whether you&apos;re studying for an exam, writing a paper, analyzing data, or solving
                a case — everything stays connected in one private library.
              </p>
            </div>
            <Link
              href="/vault"
              className="text-[13px] font-medium text-[#73d7b5] hover:text-white transition-colors whitespace-nowrap"
            >
              Upload your first file →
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

        {/* Who it's for */}
        <section id="who-its-for" className="border-y border-white/10 bg-[#102033]">
          <div className="mx-auto max-w-[1160px] px-5 py-16">
            <div className="max-w-2xl">
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                Made for everyone who learns and builds knowledge
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#9fb3c6]">
                Designed to feel effortless on day one — whether you&apos;re preparing for finals,
                guiding a classroom, or evaluating real-world data.
              </p>
            </div>

            <div className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
              {audiences.map((person) => {
                const Icon = person.icon;
                return (
                  <div key={person.title}>
                    <Icon className="h-5 w-5" style={{ color: person.color }} aria-hidden="true" />
                    <h3 className="mt-3.5 text-sm font-semibold text-white">{person.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#9fb3c6]">{person.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Why Kivo — Vision, Trust & Builder Note for Recruiters / Investors */}
        <section id="why-kivo" className="mx-auto max-w-[1160px] px-5 py-16">
          <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] items-start">
            <div>
              <h2 className="text-2xl font-semibold tracking-[-0.02em] text-white">
                Why Kivo is different from a generic chatbot
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-[#9fb3c6]">
                Ordinary AI chats hand out unverified answers that are easy to forget and risky to
                trust. Kivo keeps learning active, sources visible, and private knowledge strictly
                yours.
              </p>
              <p className="mt-4 text-xs leading-relaxed text-[#8fa4b8]">
                Created and engineered end to end by{" "}
                <strong className="font-medium text-[#e4ecf3]">Parth Ahuja</strong> as a live
                full-stack intelligence platform — explore the app directly, read how privacy is
                handled, or browse the source code.
              </p>
              <div className="mt-5 flex flex-wrap gap-5 text-xs font-medium text-[#73d7b5]">
                <Link href="/security" className="inline-flex items-center gap-1.5 hover:text-white">
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                  Privacy &amp; safety
                </Link>
                <a
                  href="https://github.com/parth022002/kivo-intelligence-platform"
                  target="_blank"
                  rel="noreferrer"
                  className="hover:text-white"
                >
                  View source on GitHub →
                </a>
              </div>
            </div>

            <dl className="divide-y divide-white/10 border-y border-white/10">
              {promises.map((p) => (
                <div key={p.label} className="grid gap-1 py-4 sm:grid-cols-[190px_1fr] sm:items-baseline">
                  <dt className="text-sm font-medium text-white">{p.label}</dt>
                  <dd className="text-xs leading-relaxed text-[#9fb3c6] sm:text-sm">{p.detail}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* Closing invitation */}
        <section className="border-t border-white/10 bg-[#102033]/60">
          <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-6 px-5 py-14 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-xl font-semibold tracking-[-0.02em] text-white sm:text-2xl">
                Ready to see Kivo in action?
              </h2>
              <p className="mt-1 text-sm text-[#9fb3c6]">
                Jump straight in — no account required. Upload a document or click Ask Kivo AI anytime.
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
                Contact Parth Ahuja
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Clean footer */}
      <footer className="border-t border-white/10 bg-[#102033]">
        <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-4 px-5 py-7 text-xs text-[#93a7ba] sm:flex-row sm:items-center">
          <p>
            © 2026 KIVO Intelligence Platform · Developed by{" "}
            <strong className="font-medium text-[#d8e3ed]">Parth Ahuja</strong>. All rights reserved.
          </p>
          <div className="flex flex-wrap gap-5 text-[#b5c6d6]">
            <Link href="/assistant" className="hover:text-white transition-colors">Ask AI</Link>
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
