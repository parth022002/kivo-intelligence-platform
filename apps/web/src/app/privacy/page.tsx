import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

export const metadata = {
  title: "Privacy Notice — KIVO Intelligence Platform",
  description: "How KIVO handles, isolates, retains, and deletes workspace data (DPDP Act 2023 aligned).",
};

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-[#14263b] text-white">
      <header className="border-b border-[#3a5068] bg-[#14263b]/95">
        <div className="mx-auto flex h-16 max-w-[900px] items-center justify-between px-4">
          <Link href="/" aria-label="Kivo Home">
            <KivoLogoLockup variant="on-dark" showDescriptor={false} />
          </Link>
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#c1cfdc] hover:text-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to home
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-[900px] px-4 py-12 space-y-8">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#31b58d]/40 bg-[#31b58d]/15 px-3 py-1 text-xs font-medium text-[#73d7b5]">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            DPDP Act 2023 Aligned · Effective 2026-12-20
          </span>
          <h1 className="mt-4 text-3xl font-bold tracking-tight">Privacy Notice</h1>
          <p className="mt-2 text-sm text-[#c1cfdc]">
            This Privacy Notice explains how KIVO Intelligence Platform collects, processes,
            isolates, retains, and deletes workspace data across Learn, Research, Insight, and Case
            Studios.
          </p>
        </div>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">1. Data We Process</h2>
          <ul className="list-disc pl-5 space-y-1.5">
            <li><strong className="text-white">Account identifiers:</strong> Display name and email (currently single-owner POC mode).</li>
            <li><strong className="text-white">Uploaded files &amp; text:</strong> PDF, DOCX, PPTX, and CSV files stored privately with SHA-256 checksums, plus extracted text segments (including local RapidOCR text for scanned PDFs).</li>
            <li><strong className="text-white">Studio outputs:</strong> Learning subjects, topics, tutor turns, practice attempts, research briefs, CSV audit snapshots, and case decision memos.</li>
            <li><strong className="text-white">Security logs:</strong> Redacted correlation IDs, RBAC outcomes, and upload/delete audit events (never raw prompts, document text, passwords, API keys, or signed URLs).</li>
          </ul>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">2. How Data Is Used &amp; Infrastructure Processors</h2>
          <p>
            KIVO does <strong className="text-white">not</strong> sell your data or train foundation
            models on your private uploads. We rely on the following infrastructure processors:
          </p>
          <ul className="list-disc pl-5 space-y-1.5">
            <li><strong className="text-white">Neon (PostgreSQL + pgvector):</strong> Database storage enforced with <code className="text-[#73d7b5]">FORCE ROW LEVEL SECURITY</code> and least-privilege <code className="text-[#73d7b5]">NOBYPASSRLS</code> runtime access.</li>
            <li><strong className="text-white">Cloudflare R2:</strong> Private S3-compatible object storage accessed via short-lived (5-minute) signed URLs.</li>
            <li><strong className="text-white">Upstash Redis:</strong> TLS-encrypted cache, rate limiting, and background task broker.</li>
            <li><strong className="text-white">Groq &amp; OpenRouter:</strong> AI inference for matched evidence passages only (review their respective data-retention policies before uploading highly sensitive records).</li>
            <li><strong className="text-white">LangSmith (optional):</strong> Content-redacting observability (emails, API keys, signed URLs, prompts, and source chunks scrubbed automatically).</li>
          </ul>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">3. Retention &amp; Deletion</h2>
          <ul className="list-disc pl-5 space-y-1.5">
            <li><strong className="text-white">Source &amp; workspace deletion:</strong> Cascades across database rows and deletes stored files from private object storage.</li>
            <li><strong className="text-white">Deletion tombstones:</strong> Retained for 30 days strictly to prevent deleted items from reappearing during backup restores.</li>
            <li><strong className="text-white">Export links:</strong> Expire automatically after 7 days.</li>
            <li><strong className="text-white">Security audit logs:</strong> Retained for 180 days for operational security and CERT-In readiness.</li>
          </ul>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">4. Your Rights (DPDP Act 2023)</h2>
          <p>
            You may access, export, correct, or permanently delete your workspace data and uploaded
            sources at any time from inside the app. For privacy requests or grievances during
            commercial operation, contact the designated Grievance Officer listed in your
            deployment notice.
          </p>
        </section>

        <p className="rounded-[10px] border border-amber-400/30 bg-amber-400/10 p-4 text-xs text-amber-200">
          <strong>Pre-commercial notice:</strong> This published policy reflects KIVO&apos;s
          implemented engineering controls and is provided as a POC transparency notice. Have a
          licensed Indian advocate review entity details and grievance contacts before broad
          commercial public launch.
        </p>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#3a5068] pt-5 text-xs text-[#93a7ba]">
          <p>© 2026 KIVO Intelligence Platform · Developed by <strong className="text-white">Parth Ahuja</strong>.</p>
          <div className="flex gap-4 text-[#73d7b5]">
            <Link href="/contact" className="hover:underline">Contact</Link>
            <Link href="/terms" className="hover:underline">Terms of Service</Link>
            <Link href="/security" className="hover:underline">Security Standard</Link>
          </div>
        </div>
      </main>
    </div>
  );
}
