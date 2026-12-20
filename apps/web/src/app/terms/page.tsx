import Link from "next/link";
import { ArrowLeft, FileText } from "lucide-react";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";

export const metadata = {
  title: "Terms of Service — KIVO Intelligence Platform",
  description: "Terms governing access, uploaded content rights, and AI-assisted outputs on KIVO.",
};

export default function TermsPage() {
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
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#6dceaa]/40 bg-[#153d33] px-3 py-1 text-xs font-medium text-[#a6e9d2]">
            <FileText className="h-3.5 w-3.5" aria-hidden="true" />
            Terms of Service · Effective 2026-12-20
          </span>
          <h1 className="mt-4 text-3xl font-bold tracking-tight">Terms of Service</h1>
          <p className="mt-2 text-sm text-[#c1cfdc]">
            By accessing KIVO Intelligence Platform, you agree to these Terms covering acceptable
            use, uploaded content ownership, and AI-assisted outputs.
          </p>
        </div>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">1. Uploaded Content &amp; Rights</h2>
          <ul className="list-disc pl-5 space-y-1.5">
            <li>You retain full ownership and intellectual property rights in files and notes you upload.</li>
            <li>Uploading a document confirms you have the lawful right or license to store and process it in your private workspace.</li>
            <li>Do not upload malware, illegal material, or unauthorized confidential third-party data.</li>
          </ul>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">2. AI-Assisted Output &amp; OCR Disclaimer</h2>
          <p>
            KIVO combines deterministic Python checks, a server-issued Citation Resolver, and
            external inference providers (Groq and OpenRouter). Generated explanations, research
            syntheses, data summaries, OCR-extracted text (<code className="text-[#73d7b5]">OCR_APPLIED</code>),
            and case recommendations may contain errors. Always verify critical figures and claims
            against primary source documents. Final decision authority always remains with you.
          </p>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">3. Acceptable Use</h2>
          <p>
            You agree not to bypass authentication, workspace isolation, upload validation, rate
            limits, or malware protections; scrape or reverse-engineer the platform; or attempt to
            access another workspace&apos;s data.
          </p>
        </section>

        <section className="space-y-3 rounded-[12px] border border-[#3a5068] bg-[#1c3048] p-6 text-sm leading-relaxed text-[#c1cfdc]">
          <h2 className="text-lg font-semibold text-white">4. Service Availability (POC Notice)</h2>
          <p>
            KIVO is currently provided &ldquo;as is&rdquo; without uptime SLAs or warranties during
            proof-of-concept operation. Keep independent backups of important documents. You may
            delete sources or workspaces at any time.
          </p>
        </section>

        <p className="rounded-[10px] border border-amber-400/30 bg-amber-400/10 p-4 text-xs text-amber-200">
          <strong>Pre-commercial notice:</strong> These published terms reflect KIVO&apos;s current
          POC operation. Have a licensed Indian advocate approve operator entity details and
          jurisdiction before commercial public launch.
        </p>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#3a5068] pt-5 text-xs text-[#93a7ba]">
          <p>© 2026 KIVO Intelligence Platform · Developed by <strong className="text-white">Parth Ahuja</strong>.</p>
          <div className="flex gap-4 text-[#73d7b5]">
            <Link href="/contact" className="hover:underline">Contact</Link>
            <Link href="/privacy" className="hover:underline">Privacy Notice</Link>
            <Link href="/security" className="hover:underline">Security Standard</Link>
          </div>
        </div>
      </main>
    </div>
  );
}
