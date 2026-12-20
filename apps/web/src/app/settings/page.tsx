"use client";

import { useState } from "react";
import { Download, Moon, ShieldCheck, Sun, Trash2 } from "lucide-react";
import { AppShell } from "@/components/shell/app-shell";
import { useKivoTheme } from "@/components/providers";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";
import { apiRequest } from "@/lib/api-client";

export default function SettingsPage() {
  const { theme, setTheme } = useKivoTheme();
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [adultConfirmed, setAdultConfirmed] = useState(false);
  const [deletePhrase, setDeletePhrase] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  async function handleExportData() {
    setMessage(null);
    try {
      const data = await apiRequest<Record<string, unknown>>("/privacy/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "kivo-personal-data-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setMessage("Personal data export downloaded.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Sign in first to export your data.");
    }
  }

  async function handleDeleteAccount(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      const res = await apiRequest<{ status: string; request_id?: string }>(
        "/privacy/deletion-requests",
        {
          method: "POST",
          body: JSON.stringify({ confirm_phrase: deletePhrase }),
        }
      );
      setMessage(`Deletion request status: ${res.status}.`);
      setDeletePhrase("");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Sign in first to submit deletion requests.");
    }
  }

  return (
    <AppShell
      title="Settings & Privacy"
      subtitle="Appearance, timezone, consent controls, data export, and deletion rights"
    >
      <div className="max-w-3xl space-y-6">
        <Card className="p-6 space-y-4">
          <h2 className="text-base font-semibold">Appearance &amp; preferences</h2>
          <div className="flex flex-wrap items-center gap-3">
            <Button
              variant={theme === "dark" ? "primary" : "secondary"}
              onClick={() => setTheme("dark")}
            >
              <Moon className="h-4 w-4" aria-hidden="true" />
              Dark Navy (default)
            </Button>
            <Button
              variant={theme === "light" ? "primary" : "secondary"}
              onClick={() => setTheme("light")}
            >
              <Sun className="h-4 w-4" aria-hidden="true" />
              Light Canvas
            </Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 pt-2">
            <div>
              <label htmlFor="pref-tz" className="mb-1 block text-xs font-medium text-[var(--kivo-text-secondary)]">
                Timezone (for spaced review scheduling)
              </label>
              <select
                id="pref-tz"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                className="w-full rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3 py-2 text-sm text-[var(--kivo-text)]"
              >
                <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
              </select>
            </div>
            <div className="flex items-end pb-1.5">
              <label className="flex items-center gap-2 text-xs text-[var(--kivo-text-secondary)] cursor-pointer">
                <input
                  type="checkbox"
                  checked={adultConfirmed}
                  onChange={(e) => setAdultConfirmed(e.target.checked)}
                  className="accent-[#31b58d]"
                />
                I confirm I am 18+ (adult-first Release 1)
              </label>
            </div>
          </div>
        </Card>

        <Card className="p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[#31b58d]" aria-hidden="true" />
              <h2 className="text-base font-semibold">Privacy Centre &amp; Data Rights</h2>
            </div>
            <Badge tone="neutral">DPDP-ready design</Badge>
          </div>
          <p className="text-sm text-[var(--kivo-text-secondary)]">
            Private uploads are never used to train foundation models by default. You can export
            your account record or request lineage-aware deletion at any time. Deleted records
            maintain a 30-day tombstone so backup restores cannot resurrect erased content.
          </p>
          <Button variant="secondary" onClick={handleExportData}>
            <Download className="h-4 w-4" aria-hidden="true" />
            Export my data (JSON)
          </Button>
        </Card>

        <Card className="p-6 space-y-3 border-red-500/30">
          <h2 className="text-base font-semibold text-red-300">Request account closure</h2>
          <p className="text-xs text-[var(--kivo-text-secondary)]">
            Type <code>DELETE</code> to submit an authenticated deletion request. Backup tombstones expire after 30 days.
          </p>
          <form onSubmit={handleDeleteAccount} className="flex flex-wrap gap-2">
            <Input
              value={deletePhrase}
              onChange={(e) => setDeletePhrase(e.target.value)}
              placeholder="Type DELETE to confirm"
              className="max-w-xs"
            />
            <Button type="submit" variant="danger" disabled={deletePhrase.trim().toUpperCase() !== "DELETE"}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              Request deletion
            </Button>
          </form>
        </Card>

        {message && (
          <p className="text-sm text-[#73d7b5]" role="status">
            {message}
          </p>
        )}
      </div>
    </AppShell>
  );
}
