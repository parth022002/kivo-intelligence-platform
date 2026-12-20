import Link from "next/link";
import { ArrowRight, CheckCircle2, LineChart } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { Badge, Card } from "@/components/ui/primitives";

const plannedStages = [
  "Immutable Dataset Intake — CSV & XLSX with explicit sheet, header & grain preview",
  "AI Data Auditor — missingness, duplicates, outliers, type drift & quality caveats",
  "Reversible Cleaning Plan — before/after preview and user approval creating new versions",
  "Explicit KPI Definitions — formula, denominator, unit, grain & freshness",
  "Story-Led Dashboards — cross-filtering, drill-through & accessible table alternatives",
];

export default function InsightPage() {
  return (
    <AppShell title="Kivo Insight" subtitle="Planned studio · Phase 5 / 6">
      <div className="max-w-3xl space-y-6">
        <Card className="p-7">
          <div className="flex items-center justify-between gap-3">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#153d33] text-[#d5f477]">
              <LineChart className="h-5 w-5" aria-hidden="true" />
            </span>
            <Badge tone="insight">Planned · Post-Learn Pilot</Badge>
          </div>
          <h2 className="mt-5 text-2xl font-bold">Transparent, reproducible data intelligence</h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--kivo-text-secondary)]">
            Kivo Insight is staged after the Learn MVP and shares the exact same workspace,
            lineage, and permission foundation. No placeholder charts or fake datasets are shown
            until the isolated analytics worker passes security and reproducibility gates.
          </p>
          <ul className="mt-6 space-y-2.5">
            {plannedStages.map((s) => (
              <li key={s} className="flex items-start gap-2.5 text-sm text-[var(--kivo-text-secondary)]">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#d5f477]" aria-hidden="true" />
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
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
