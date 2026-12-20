import Link from "next/link";
import { ArrowRight, Compass, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Card } from "@/components/ui/primitives";

const plannedStages = [
  "Research Brief — question, population, date range & inclusion/exclusion criteria",
  "Discovery — permitted scholarly metadata APIs (OpenAlex, Crossref, Europe PMC) with SSRF controls",
  "Screening — Include / Exclude / Maybe decisions with explicit rationales & reviewer history",
  "Extraction & Evidence Matrix — structured study design, sample, findings & exact quotes",
  "Contradiction Explorer & Cited Synthesis — separate agreement, conflict & insufficient evidence",
];

export default function ResearchPage() {
  return (
    <AppShell title="Kivo Research" subtitle="Planned studio · Phase 5 / 6">
      <div className="max-w-3xl space-y-6">
        <Card className="p-7">
          <div className="flex items-center justify-between gap-3">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#153d33] text-[#a6e9d2]">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </span>
            <Badge tone="research">Planned · Post-Learn Pilot</Badge>
          </div>
          <h2 className="mt-5 text-2xl font-bold">Evidence-based research workflows</h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--kivo-text-secondary)]">
            Kivo Research is intentionally staged behind Release 1 so the shared Knowledge Vault
            and Evidence Intelligence foundation can be proven first through Kivo Learn. It will
            activate after Gate G5 pilot evidence confirms demand and provider data rights.
          </p>
          <ul className="mt-6 space-y-2.5">
            {plannedStages.map((s) => (
              <li key={s} className="flex items-start gap-2.5 text-sm text-[var(--kivo-text-secondary)]">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#a6e9d2]" aria-hidden="true" />
                <span>{s}</span>
              </li>
            ))}
          </ul>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              href="/learn"
              className="inline-flex items-center gap-2 rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]"
            >
              Use Kivo Learn now
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              href="/vault"
              className="inline-flex items-center gap-2 rounded-[10px] border border-[var(--kivo-border-strong)] px-4 py-2 text-sm font-medium text-[var(--kivo-text)]"
            >
              Open Knowledge Vault
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
