import Link from "next/link";
import { ArrowLeft, CheckCircle2, FileLock2, ShieldCheck, Trash2, UserCheck } from "lucide-react";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

const pillars = [
  {
    icon: UserCheck,
    title: "Identity & Workspace Isolation",
    body: "This POC build runs in single-owner POC Mode (no Clerk login wall) so every workflow runs directly against Neon Postgres. Optional fail-closed RS256 OIDC/Clerk verification remains available behind AUTH_MODE=clerk for multi-user production, alongside PostgreSQL FORCE ROW LEVEL SECURITY.",
  },
  {
    icon: FileLock2,
    title: "Private Immutable Storage & Upload Defense",
    body: "Uploaded PDF, DOCX, and PPTX files stay in private object storage under opaque server-generated keys. Uploads validate extensions, MIME types, magic bytes, zip-bomb ratios, macros, and SHA-256 checksums.",
  },
  {
    icon: ShieldCheck,
    title: "Evidence-First AI & Prompt-Injection Boundaries",
    body: "Retrieved passages are isolated inside untrusted data delimiters and never override system instructions or permissions. Server-issued citation tags prevent fabricated page or source references.",
  },
  {
    icon: Trash2,
    title: "Privacy Rights & Lineage-Aware Deletion",
    body: "No private uploads are used to train foundation models by default. Users control personal data exports, consent records, source deletion, and account closure with backup tombstone replay.",
  },
];

export default function SecurityPage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white">
      <header className="border-b border-[#3a5068]/70 bg-[#14263b]/90">
        <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between px-4 lg:px-6">
          <Link href="/" aria-label="Kivo Home">
            <KivoLogoLockup variant="on-dark" />
          </Link>
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-[#c1cfdc] hover:text-white"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to home
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-[1200px] px-4 py-14 lg:px-6">
        <div className="max-w-3xl">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#73d7b5]">
            Trust, Security &amp; Privacy
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">
            Built to protect your sources, reasoning, and workspace privacy
          </h1>
          <p className="mt-4 text-base leading-relaxed text-[#c1cfdc]">
            Kivo follows a defense-in-depth standard covering Release 1 authentication,
            authorization, document parsing, AI safety, data minimization, and India DPDP
            Act readiness. Release 1 is designed for adult learners.
          </p>
        </div>

        <div className="mt-10 grid gap-5 md:grid-cols-2">
          {pillars.map((p) => {
            const Icon = p.icon;
            return (
              <div key={p.title} className="rounded-[12px] border border-[#3a5068] bg-[#263b52] p-6">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-[10px] bg-[#153d33] text-[#73d7b5]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <h2 className="mt-4 text-lg font-semibold text-white">{p.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-[#c1cfdc]">{p.body}</p>
              </div>
            );
          })}
        </div>

        <section className="mt-12 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6">
          <h2 className="text-lg font-semibold text-white">Upload &amp; AI Safety Limits</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-sm text-[#c1cfdc]">
            {[
              "Allowed: PDF, DOCX, PPTX, CSV",
              "Max size: 25 MB per file",
              "Max 150 pages / 100 slides",
              "Local RapidOCR enabled",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#31b58d]" aria-hidden="true" />
                <span>{item}</span>
              </div>
            ))}
          </div>
          <p className="mt-5 text-xs text-[#93a7ba]">
            Important note: Kivo security documentation describes engineering controls — not a
            formal legal opinion or independent certification.
          </p>
        </section>

        <footer className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-[#3a5068] pt-5 text-xs text-[#93a7ba]">
          <p>© 2026 KIVO Intelligence Platform · Developed by <strong className="text-white">Parth Ahuja</strong>.</p>
          <div className="flex gap-4 text-[#73d7b5]">
            <Link href="/contact" className="hover:underline">Contact</Link>
            <Link href="/privacy" className="hover:underline">Privacy</Link>
            <Link href="/terms" className="hover:underline">Terms</Link>
          </div>
        </footer>
      </main>
    </div>
  );
}
