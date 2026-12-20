import Link from "next/link";
import { ArrowRight, Briefcase, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Card } from "@/components/ui/primitives";

const plannedStages = [
  "Case Brief & Source Facts — strictly distinguish verified facts from assumptions",
  "Editable Issue Trees — decompose complex decision problems collaboratively",
  "Framework Rationale — explain fit, required inputs & blind spots (no blind templates)",
  "Deterministic Calculations & Scenarios — best/base/worst sensitivity with explicit units",
  "Reviewable Decision Memo — evidence-linked trade-offs with user final decision control",
];

export default function CasePage() {
  return (
    <AppShell title="Kivo Case" subtitle="Planned studio · Phase 7">
      <div className="max-w-3xl space-y-6">
        <Card className="p-7">
          <div className="flex items-center justify-between gap-3">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#153d33] text-[#6dceaa]">
              <Briefcase className="h-5 w-5" aria-hidden="true" />
            </span>
            <Badge tone="case">Planned · Phase 7</Badge>
          </div>
          <h2 className="mt-5 text-2xl font-bold">Structured case reasoning &amp; decision analysis</h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--kivo-text-secondary)]">
            Full Case Studio and Decision Simulation follow Research and Insight once Evidence
            Intelligence and deterministic calculation pipelines are mature. Simple concept-application
            prompts are available inside Kivo Learn (R1.5).
          </p>
          <ul className="mt-6 space-y-2.5">
            {plannedStages.map((s) => (
              <li key={s} className="flex items-start gap-2.5 text-sm text-[var(--kivo-text-secondary)]">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#6dceaa]" aria-hidden="true" />
                <span>{s}</span>
              </li>
            ))}
          </ul>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              href="/learn"
              className="inline-flex items-center gap-2 rounded-[10px] bg-[var(--kivo-primary-bg)] px-4 py-2 text-sm font-semibold text-[var(--kivo-primary-text)]"
            >
              Open Kivo Learn
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
