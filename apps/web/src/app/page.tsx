import Link from "next/link";
import type { CSSProperties } from "react";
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
import { Reveal } from "@/components/ui/reveal";

const studios = [
  {
    name: "Kivo Learn",
    desc: "Study smarter and actually remember what you read — from exam prep to deep mastery.",
    href: "/learn",
    icon: BookOpen,
    accent: "#31b58d",
    tint: "rgba(49, 181, 141, 0.14)",
    glow: "rgba(49, 181, 141, 0.12)",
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
    accent: "#73d7b5",
    tint: "rgba(115, 215, 181, 0.14)",
    glow: "rgba(115, 215, 181, 0.11)",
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
    accent: "#c7ea63",
    tint: "rgba(199, 234, 99, 0.14)",
    glow: "rgba(199, 234, 99, 0.09)",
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
    accent: "#60a5fa",
    tint: "rgba(96, 165, 250, 0.14)",
    glow: "rgba(96, 165, 250, 0.1)",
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
    tint: "rgba(49, 181, 141, 0.14)",
    glow: "rgba(49, 181, 141, 0.1)",
  },
  {
    title: "Professors & Educators",
    desc: "Encourage genuine critical thinking with hint-first guidance and transparent citations tied directly to course material.",
    icon: Users,
    color: "#73d7b5",
    tint: "rgba(115, 215, 181, 0.14)",
    glow: "rgba(115, 215, 181, 0.1)",
  },
  {
    title: "Researchers & Analysts",
    desc: "Synthesize papers, audit CSV datasets, and verify every claim against its original page or slide in seconds.",
    icon: FlaskConical,
    color: "#c7ea63",
    tint: "rgba(199, 234, 99, 0.14)",
    glow: "rgba(199, 234, 99, 0.08)",
  },
  {
    title: "Lifelong Learners",
    desc: "Organize books, reports, and personal notes inside one calm, private library built to grow with your curiosity.",
    icon: Lightbulb,
    color: "#60a5fa",
    tint: "rgba(96, 165, 250, 0.14)",
    glow: "rgba(96, 165, 250, 0.09)",
  },
];

const promises = [
  {
    label: "Proof with every answer",
    detail: "Click any citation to read the exact page or slide — never guess whether AI made something up.",
    color: "#31b58d",
  },
  {
    label: "Your files stay private",
    detail: "Every workspace is strictly isolated and your documents are never used to train AI models.",
    color: "#73d7b5",
  },
  {
    label: "Teaches before telling",
    detail: "Built for real comprehension, giving thoughtful clues and guiding questions before direct answers.",
    color: "#c7ea63",
  },
  {
    label: "Works with everyday files",
    detail: "Upload PDFs (including scanned pages), Word documents, PowerPoint slides, and CSV spreadsheets.",
    color: "#60a5fa",
  },
];

const exampleSteps = [
  { label: "Searched your library", detail: "Matched Finance Ch. 4 notes", color: "#73d7b5", cls: "kivo-stagger-3" },
  { label: "Verified exact page", detail: "Page 12 · Capital Budgeting", color: "#31b58d", cls: "kivo-stagger-4" },
  { label: "Checked understanding", detail: "Chose hint-first study mode", color: "#c7ea63", cls: "kivo-stagger-5" },
  { label: "Confirmed accuracy", detail: "All claims linked to source", color: "#60a5fa", cls: "kivo-stagger-6" },
];

const highlights = [
  { value: "4 Studios", label: "Learn to Case", color: "#31b58d" },
  { value: "Exact Page", label: "Source Citations", color: "#73d7b5" },
  { value: "All Formats", label: "PDF · Slides · CSV", color: "#c7ea63" },
  { value: "No Sign-Up", label: "Try Instantly", color: "#60a5fa" },
];

export default function HomePage() {
  return (
    <div className="kivo-page-canvas min-h-screen text-white flex flex-col overflow-x-clip">
      {/* Slim sticky navigation blended cleanly onto the unified canvas */}
      <header className="sticky top-0 z-40 border-b border-white/[0.08] bg-[#0f1f30]/75 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1160px] items-center justify-between px-5">
          <Link href="/" aria-label="Kivo Intelligence Platform" className="kivo-btn-press">
            <KivoLogoLockup variant="on-dark" showDescriptor={false} />
          </Link>
          <nav
            className="hidden items-center gap-6 text-[13px] font-medium text-[#b5c6d6] md:flex"
            aria-label="Primary"
          >
            <a href="#studios" className="hover:text-[#73d7b5] transition-colors">Studios</a>
            <a href="#who-its-for" className="hover:text-[#73d7b5] transition-colors">Who it&apos;s for</a>
            <a href="#why-kivo" className="hover:text-[#73d7b5] transition-colors">Why Kivo</a>
            <Link href="/security" className="hover:text-[#73d7b5] transition-colors">Privacy &amp; trust</Link>
            <Link href="/contact" className="hover:text-[#73d7b5] transition-colors">Contact</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/assistant"
              className="kivo-btn-press hidden sm:inline-flex items-center gap-1.5 rounded-[8px] border border-[#c7ea63]/35 bg-[#c7ea63]/10 px-3 py-1.5 text-[13px] font-medium text-[#e7f8b0] hover:bg-[#c7ea63]/20 hover:border-[#c7ea63]/60"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
              Ask Kivo AI
            </Link>
            <Link
              href="/app"
              className="kivo-btn-press inline-flex items-center gap-1.5 rounded-[8px] bg-[linear-gradient(135deg,#31b58d_0%,#73d7b5_100%)] px-3.5 py-1.5 text-[13px] font-semibold text-[#0b231d] hover:brightness-105"
            >
              Open app
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main className="relative flex-1">
        {/* Continuous ambient light pools that flow smoothly across sections with ZERO hard cutoffs */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 overflow-hidden"
        >
          <div className="kivo-hero-orb-teal kivo-orb-a absolute -left-36 -top-24 h-[560px] w-[560px] rounded-full blur-3xl" />
          <div className="kivo-hero-orb-lime kivo-orb-b absolute -right-28 top-[120px] h-[520px] w-[520px] rounded-full blur-3xl" />
          <div className="kivo-hero-orb-mint kivo-orb-a absolute left-[35%] top-[520px] h-[520px] w-[620px] rounded-full blur-3xl" />
          <div className="kivo-hero-orb-teal kivo-orb-b absolute -left-40 top-[1180px] h-[540px] w-[540px] rounded-full blur-3xl opacity-75" />
          <div className="kivo-hero-orb-lime kivo-orb-a absolute -right-32 top-[1680px] h-[520px] w-[520px] rounded-full blur-3xl opacity-75" />
        </div>

        {/* Hero — balanced 2-column layout with seamlessly masked ambient canvas */}
        <section className="relative">
          <div className="pointer-events-none absolute inset-x-0 top-0 h-[620px]">
            <HeroAmbientCanvas />
          </div>

          <div className="relative z-10 mx-auto max-w-[1160px] px-5 pt-16 pb-20 lg:pt-20 lg:pb-24">
            <div className="grid items-center gap-12 lg:grid-cols-[1.08fr_0.92fr]">
              <div className="kivo-enter">
                <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-[#73d7b5]/30 bg-[#153d33]/65 px-3 py-1 text-xs font-medium text-[#a6e9d2]">
                  <span className="kivo-pulse-dot inline-block h-1.5 w-1.5 rounded-full bg-[#c7ea63]" />
                  <span>AI-powered learning, research &amp; insight</span>
                </div>

                <h1 className="text-4xl font-semibold tracking-[-0.03em] text-white sm:text-[54px] sm:leading-[1.06] text-balance">
                  Learn. Discover.{" "}
                  <span className="kivo-gradient-text">Understand.</span>
                </h1>
                <p className="mt-4 max-w-[50ch] text-base leading-relaxed text-[#c6d5e3] sm:text-lg">
                  Turn your lectures, readings, papers, and spreadsheets into one calm workspace
                  where AI teaches with proof — every answer links right back to the exact page.
                </p>

                <div className="mt-7 flex flex-wrap items-center gap-3">
                  <Link
                    href="/app"
                    className="kivo-btn-press group inline-flex items-center gap-2 rounded-[10px] bg-[linear-gradient(135deg,#31b58d_0%,#73d7b5_100%)] px-5 py-2.5 text-sm font-semibold text-[#0b231d] shadow-[0_10px_28px_rgba(49,181,141,0.26)] hover:brightness-105"
                  >
                    Start exploring free
                    <ArrowRight className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
                  </Link>
                  <Link
                    href="/assistant"
                    className="kivo-btn-press inline-flex items-center gap-2 rounded-[10px] border border-[#c7ea63]/35 bg-[#c7ea63]/10 px-5 py-2.5 text-sm font-medium text-white hover:bg-[#c7ea63]/20 hover:border-[#c7ea63]/60"
                  >
                    <Sparkles className="h-4 w-4 text-[#c7ea63]" aria-hidden="true" />
                    Try Kivo AI
                  </Link>
                  <Link
                    href="/contact"
                    className="px-2 py-2 text-sm font-medium text-[#b5c6d6] hover:text-[#73d7b5] transition-colors"
                  >
                    Share feedback →
                  </Link>
                </div>

                {/* Razor-aligned single-line quick highlights */}
                <dl className="mt-9 grid grid-cols-2 gap-x-6 gap-y-5 border-t border-white/10 pt-6 sm:grid-cols-4">
                  {highlights.map((item) => (
                    <div key={item.label} className="min-w-0">
                      <dt className="flex items-center gap-1.5 text-[11px] text-[#9fb3c6] whitespace-nowrap">
                        <span
                          className="inline-block h-1.5 w-1.5 shrink-0 rounded-full"
                          style={{ backgroundColor: item.color }}
                        />
                        <span className="truncate">{item.label}</span>
                      </dt>
                      <dd className="mt-1 text-[15px] font-semibold text-white whitespace-nowrap">
                        {item.value}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>

              {/* Right: Gently floating study experience preview */}
              <div className="kivo-stagger-2">
                <div className="kivo-float relative rounded-[16px] border border-[#73d7b5]/28 bg-[#0f2032]/90 backdrop-blur-md shadow-[0_24px_60px_rgba(0,0,0,0.42),0_0_44px_rgba(49,181,141,0.12)] overflow-hidden">
                  <div
                    aria-hidden="true"
                    className="h-[2px] w-full bg-[linear-gradient(90deg,#31b58d_0%,#73d7b5_45%,#c7ea63_80%,#60a5fa_100%)]"
                  />

                  <div className="kivo-preview-topbar flex items-center justify-between border-b border-white/10 px-4 py-2.5">
                    <div className="flex items-center gap-2 text-xs font-medium text-white">
                      <span className="relative flex h-2.5 w-2.5 items-center justify-center">
                        <span className="kivo-ping-soft absolute inset-0 rounded-full bg-[#c7ea63]/60" />
                        <span className="relative h-2 w-2 rounded-full bg-[#c7ea63]" />
                      </span>
                      <span>Kivo AI Study Assistant</span>
                    </div>
                    <span className="rounded-full border border-[#a6e9d2]/30 bg-[#0f1f30]/55 px-2 py-0.5 text-[10px] font-medium text-[#a6e9d2]">
                      Example preview
                    </span>
                  </div>

                  <div className="p-5 space-y-4">
                    <div className="rounded-[10px] border border-white/10 bg-[#14263b]/85 px-4 py-3 text-xs leading-relaxed text-[#eaf1f7]">
                      “What does Net Present Value tell us, and when should a project be accepted?”
                    </div>

                    <ul className="space-y-2">
                      {exampleSteps.map((s) => (
                        <li
                          key={s.label}
                          className={`${s.cls} flex items-center justify-between gap-3 rounded-[8px] border border-white/[0.07] bg-white/[0.03] px-3 py-2 text-xs`}
                        >
                          <div className="flex items-center gap-2.5 min-w-0">
                            <span
                              className="h-2 w-2 rounded-full shrink-0"
                              style={{ backgroundColor: s.color }}
                            />
                            <span className="font-medium text-white shrink-0">{s.label}</span>
                          </div>
                          <span className="truncate text-[11px] text-[#9fb3c6]">{s.detail}</span>
                        </li>
                      ))}
                    </ul>

                    <div className="rounded-[10px] border border-[#31b58d]/38 bg-[linear-gradient(135deg,rgba(21,61,51,0.58)_0%,rgba(49,181,141,0.16)_100%)] p-4 text-xs leading-relaxed text-[#eaf1f7]">
                      <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-[#a6e9d2]">
                        <CheckCircle2 className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
                        <span>Grounded in your own notes</span>
                      </div>
                      <p>
                        NPV compares today&apos;s value of future cash inflows against the upfront
                        cost{" "}
                        <span className="rounded bg-[#31b58d]/30 px-1.5 py-0.5 text-[10px] font-medium text-[#c8f5e6]">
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
          </div>
        </section>

        {/* Soft fading divider — never slices ambient glow */}
        <div className="mx-auto max-w-[1160px] px-5">
          <div className="kivo-divider" />
        </div>

        {/* Four studios — unified card recipe */}
        <section id="studios" className="relative z-10 mx-auto max-w-[1160px] px-5 py-20">
          <Reveal>
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-[#73d7b5]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#31b58d]" />
                  Four Connected Studios
                </span>
                <h2 className="mt-2 text-2xl font-semibold tracking-[-0.02em] text-white sm:text-3xl">
                  One workspace. Four ways to think better.
                </h2>
                <p className="mt-2 max-w-[58ch] text-sm leading-relaxed text-[#a6b8ca]">
                  Whether you&apos;re studying for an exam, writing a paper, analyzing data, or
                  solving a case — everything stays connected in one private library.
                </p>
              </div>
              <Link
                href="/vault"
                className="shrink-0 text-[13px] font-medium text-[#73d7b5] hover:text-[#c7ea63] transition-colors whitespace-nowrap"
              >
                Upload your first file →
              </Link>
            </div>
          </Reveal>

          <div className="mt-9 grid gap-5 sm:grid-cols-2">
            {studios.map((s, idx) => {
              const Icon = s.icon;
              return (
                <Reveal key={s.name} delayMs={idx * 70}>
                  <Link
                    href={s.href}
                    style={
                      {
                        "--card-accent": `${s.accent}88`,
                        backgroundImage: `radial-gradient(95% 95% at 0% 0%, ${s.glow} 0%, transparent 62%)`,
                      } as CSSProperties
                    }
                    className="kivo-surface-card kivo-card-glow group flex h-full flex-col justify-between rounded-[16px] p-6 sm:p-7"
                  >
                    <div>
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <span
                            className="inline-flex h-10 w-10 items-center justify-center rounded-[11px] border border-white/10 transition-transform duration-200 group-hover:scale-105"
                            style={{ backgroundColor: s.tint, color: s.accent }}
                          >
                            <Icon className="h-5 w-5" aria-hidden="true" />
                          </span>
                          <h3 className="text-lg font-semibold text-white">{s.name}</h3>
                        </div>
                        <ArrowUpRight
                          className="h-4 w-4 text-[#8fa4b8] transition-all duration-150 group-hover:text-white group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                          aria-hidden="true"
                        />
                      </div>
                      <p className="mt-3.5 text-sm leading-relaxed text-[#c6d5e3]">{s.desc}</p>
                      <ul className="mt-4 space-y-2 text-xs text-[#9fb3c6]">
                        {s.features.map((f) => (
                          <li key={f} className="flex items-center gap-2">
                            <span
                              className="h-1.5 w-1.5 rounded-full shrink-0"
                              style={{ backgroundColor: s.accent }}
                            />
                            <span>{f}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </Link>
                </Reveal>
              );
            })}
          </div>
        </section>

        <div className="mx-auto max-w-[1160px] px-5">
          <div className="kivo-divider" />
        </div>

        {/* Who it's for — seamless on the exact same canvas */}
        <section id="who-its-for" className="relative z-10 mx-auto max-w-[1160px] px-5 py-20">
          <Reveal>
            <div className="max-w-2xl">
              <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-[#c7ea63]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#c7ea63]" />
                Built for People
              </span>
              <h2 className="mt-2 text-2xl font-semibold tracking-[-0.02em] text-white sm:text-3xl">
                Made for everyone who learns and builds knowledge
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#a6b8ca]">
                Designed to feel effortless on day one — whether you&apos;re preparing for finals,
                guiding a classroom, or evaluating real-world data.
              </p>
            </div>
          </Reveal>

          <div className="mt-9 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {audiences.map((person, idx) => {
              const Icon = person.icon;
              return (
                <Reveal key={person.title} delayMs={idx * 70}>
                  <div
                    style={
                      {
                        "--card-accent": `${person.color}77`,
                        backgroundImage: `radial-gradient(95% 95% at 0% 0%, ${person.glow} 0%, transparent 65%)`,
                      } as CSSProperties
                    }
                    className="kivo-surface-card kivo-card-glow flex h-full flex-col rounded-[16px] p-6"
                  >
                    <span
                      className="inline-flex h-10 w-10 items-center justify-center rounded-[11px] border border-white/10"
                      style={{ backgroundColor: person.tint, color: person.color }}
                    >
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <h3 className="mt-4 text-[15px] font-semibold text-white">{person.title}</h3>
                    <p className="mt-2 text-xs leading-relaxed text-[#a6b8ca]">{person.desc}</p>
                  </div>
                </Reveal>
              );
            })}
          </div>
        </section>

        <div className="mx-auto max-w-[1160px] px-5">
          <div className="kivo-divider" />
        </div>

        {/* Why Kivo — balanced vertical alignment + unified card system */}
        <section id="why-kivo" className="relative z-10 mx-auto max-w-[1160px] px-5 py-20">
          <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
            <Reveal>
              <div>
                <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-[#73d7b5]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#60a5fa]" />
                  Trust &amp; Clarity
                </span>
                <h2 className="mt-2 text-2xl font-semibold tracking-[-0.02em] text-white sm:text-3xl">
                  Why Kivo is different from a generic chatbot
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-[#a6b8ca]">
                  Ordinary AI chats hand out unverified answers that are easy to forget and risky to
                  trust. Kivo keeps learning active, sources visible, and private knowledge strictly
                  yours.
                </p>
                <p className="mt-4 text-xs leading-relaxed text-[#93a7ba]">
                  Created and engineered end to end by{" "}
                  <strong className="font-medium text-[#e4ecf3]">Parth Ahuja</strong> as a live
                  full-stack intelligence platform — explore the app directly, read how privacy is
                  handled, or browse the source code.
                </p>
                <div className="mt-5 flex flex-wrap gap-5 text-xs font-medium text-[#73d7b5]">
                  <Link href="/security" className="inline-flex items-center gap-1.5 hover:text-[#c7ea63] transition-colors">
                    <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                    Privacy &amp; safety
                  </Link>
                  <a
                    href="https://github.com/parth022002/kivo-intelligence-platform"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-[#c7ea63] transition-colors"
                  >
                    View source on GitHub →
                  </a>
                </div>
              </div>
            </Reveal>

            <Reveal delayMs={100}>
              <dl className="kivo-surface-card divide-y divide-white/[0.08] rounded-[16px] px-6 sm:px-7">
                {promises.map((p) => (
                  <div key={p.label} className="grid gap-1.5 py-5 sm:grid-cols-[200px_1fr] sm:items-baseline">
                    <dt className="flex items-center gap-2.5 text-sm font-medium text-white">
                      <span
                        className="h-2 w-2 rounded-full shrink-0"
                        style={{ backgroundColor: p.color }}
                      />
                      {p.label}
                    </dt>
                    <dd className="text-xs leading-relaxed text-[#a6b8ca] sm:text-sm">{p.detail}</dd>
                  </div>
                ))}
              </dl>
            </Reveal>
          </div>
        </section>

        {/* Closing invitation */}
        <section className="relative z-10 mx-auto max-w-[1160px] px-5 pb-20">
          <Reveal>
            <div className="kivo-cta-banner flex flex-col items-start justify-between gap-6 rounded-[18px] border border-[#73d7b5]/25 px-7 py-10 sm:flex-row sm:items-center sm:px-10 sm:py-12">
              <div>
                <h2 className="text-xl font-semibold tracking-[-0.02em] text-white sm:text-2xl">
                  Ready to see Kivo in action?
                </h2>
                <p className="mt-1.5 text-sm text-[#c1cfdc]">
                  Jump straight in — no account required. Upload a document or click Ask Kivo AI anytime.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Link
                  href="/app"
                  className="kivo-btn-press group inline-flex items-center gap-2 rounded-[10px] bg-[linear-gradient(135deg,#31b58d_0%,#73d7b5_100%)] px-5 py-2.5 text-sm font-semibold text-[#0b231d] shadow-[0_10px_28px_rgba(49,181,141,0.26)] hover:brightness-105"
                >
                  Open workspace
                  <ArrowRight className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
                </Link>
                <Link
                  href="/contact"
                  className="kivo-btn-press inline-flex items-center gap-2 rounded-[10px] border border-white/20 bg-white/[0.06] px-5 py-2.5 text-sm font-medium text-white hover:bg-white/[0.12] hover:border-[#73d7b5]/50"
                >
                  Contact Developer
                </Link>
              </div>
            </div>
          </Reveal>
        </section>
      </main>

      {/* Footer softly separated on the same seamless canvas */}
      <footer className="relative z-10">
        <div className="mx-auto max-w-[1160px] px-5">
          <div className="kivo-divider" />
        </div>
        <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-4 px-5 py-8 text-xs text-[#93a7ba] sm:flex-row sm:items-center">
          <p>
            © 2026 KIVO Intelligence Platform · Developed by{" "}
            <strong className="font-medium text-[#d8e3ed]">Parth Ahuja</strong>. All rights reserved.
          </p>
          <div className="flex flex-wrap gap-5 text-[#b5c6d6]">
            <Link href="/assistant" className="hover:text-[#73d7b5] transition-colors">Ask AI</Link>
            <Link href="/contact" className="hover:text-[#73d7b5] transition-colors">Contact</Link>
            <Link href="/security" className="hover:text-[#73d7b5] transition-colors">Security</Link>
            <Link href="/privacy" className="hover:text-[#73d7b5] transition-colors">Privacy</Link>
            <Link href="/terms" className="hover:text-[#73d7b5] transition-colors">Terms</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
