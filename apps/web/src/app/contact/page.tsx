"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Code2,
  Github,
  Loader2,
  Mail,
  MessageSquareHeart,
  Send,
} from "lucide-react";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";
import { Badge, Button, Card, Input, Textarea } from "@/components/ui/primitives";
import { apiRequest, KivoApiError } from "@/lib/api-client";

interface ContactSubmission {
  id: string;
  name: string;
  email: string;
  category: string;
  subject: string;
  message: string;
  occurred_at: string;
}

const CATEGORIES = [
  { id: "suggestion", label: "Suggestion" },
  { id: "issue", label: "Report an issue" },
  { id: "feedback", label: "Feedback" },
  { id: "other", label: "Other" },
] as const;

export default function ContactPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]["id"]>("suggestion");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recent, setRecent] = useState<ContactSubmission[]>([]);

  const loadRecent = useCallback(async () => {
    try {
      const res = await apiRequest<{ items: ContactSubmission[] }>("/contact");
      setRecent(res.items);
    } catch {
      // Ignore silently if API is waking up
    }
  }, []);

  useEffect(() => {
    void loadRecent();
  }, [loadRecent]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setSuccess(null);
    setError(null);
    try {
      const res = await apiRequest<{ message: string }>("/contact", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          category,
          subject: subject.trim(),
          message: message.trim(),
        }),
      });
      setSuccess(res.message);
      setName("");
      setEmail("");
      setSubject("");
      setMessage("");
      void loadRecent();
    } catch (err) {
      setError(err instanceof KivoApiError ? err.message : "Could not send message. Please retry.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#14263b] text-white flex flex-col">
      <header className="sticky top-0 z-40 border-b border-[#3a5068]/70 bg-[#14263b]/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-[1040px] items-center justify-between px-4 lg:px-6">
          <Link href="/" aria-label="Kivo Home">
            <KivoLogoLockup variant="on-dark" showDescriptor={false} />
          </Link>
          <div className="flex items-center gap-4 text-xs font-medium text-[#c1cfdc]">
            <Link href="/assistant" className="hover:text-[#c7ea63] transition-colors">
              Agentic AI
            </Link>
            <Link href="/app" className="hover:text-white transition-colors">
              Workspace
            </Link>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 hover:text-white transition-colors"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Home
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1040px] flex-1 px-4 py-12 lg:px-6">
        <div className="kivo-enter max-w-2xl">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Contact &amp; Feedback
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#c1cfdc] sm:text-base">
            Have a feature suggestion, found a bug, or want to share feedback about KIVO? Send a
            message directly below — every submission is stored securely and reviewed by{" "}
            <strong className="text-white">Parth Ahuja</strong>.
          </p>
        </div>

        <div className="mt-10 grid gap-6 lg:grid-cols-[340px_1fr]">
          {/* Developer card */}
          <div className="space-y-4">
            <Card className="p-6 kivo-stagger-1">
              <div className="flex items-center gap-3">
                <span className="inline-flex h-11 w-11 items-center justify-center rounded-[12px] bg-[#153d33] text-[#c7ea63]">
                  <Code2 className="h-5 w-5" aria-hidden="true" />
                </span>
                <div>
                  <h2 className="text-base font-semibold text-white">Parth Ahuja</h2>
                  <p className="text-xs text-[#73d7b5]">Creator &amp; Lead Developer</p>
                </div>
              </div>
              <p className="mt-4 text-xs leading-relaxed text-[#c1cfdc]">
                Built KIVO Intelligence Platform end to end — Next.js, FastAPI, LangGraph Agentic
                RAG, Neon PostgreSQL, Cloudflare R2, and Upstash Redis.
              </p>
              <div className="mt-5 space-y-2.5 text-xs">
                <a
                  href="https://github.com/parth022002/kivo-intelligence-platform/issues"
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-2 rounded-[10px] border border-[#3a5068] bg-[#1c3048] px-3 py-2 text-[#c1cfdc] hover:border-[#31b58d] hover:text-white transition-colors"
                >
                  <Github className="h-4 w-4 text-[#73d7b5]" aria-hidden="true" />
                  <span>Open an issue on GitHub</span>
                </a>
                <div className="flex items-center gap-2 rounded-[10px] border border-[#3a5068] bg-[#1c3048] px-3 py-2 text-[#c1cfdc]">
                  <Mail className="h-4 w-4 text-[#c7ea63]" aria-hidden="true" />
                  <span>Use the form for direct suggestions</span>
                </div>
              </div>
            </Card>

            {recent.length > 0 && (
              <Card className="p-5 kivo-stagger-2">
                <div className="flex items-center gap-2 mb-3">
                  <MessageSquareHeart className="h-4 w-4 text-[#73d7b5]" aria-hidden="true" />
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#c1cfdc]">
                    Recent Submissions ({recent.length})
                  </h3>
                </div>
                <ul className="space-y-2.5 max-h-[260px] overflow-y-auto pr-1">
                  {recent.slice(0, 6).map((item) => (
                    <li
                      key={item.id}
                      className="rounded-[10px] border border-[#3a5068] bg-[#1c3048] p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium truncate">{item.subject}</span>
                        <Badge tone={item.category === "issue" ? "warning" : "learn"}>
                          {item.category}
                        </Badge>
                      </div>
                      <p className="mt-1 line-clamp-2 text-[#93a7ba]">{item.message}</p>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>

          {/* Contact form */}
          <Card className="p-6 kivo-stagger-2">
            <h2 className="text-base font-semibold text-white">Send a Suggestion or Report an Issue</h2>

            {success && (
              <div className="mt-4 flex items-center gap-2 rounded-[10px] border border-[#31b58d]/50 bg-[#153d33]/60 p-3 text-sm text-[#73d7b5]">
                <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{success}</span>
              </div>
            )}
            {error && (
              <div className="mt-4 flex items-center gap-2 rounded-[10px] border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-200">
                <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="contact-name" className="text-xs font-medium text-[#c1cfdc]">
                    Your Name
                  </label>
                  <Input
                    id="contact-name"
                    required
                    minLength={2}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g., Rohan Verma"
                    className="mt-1"
                  />
                </div>
                <div>
                  <label htmlFor="contact-email" className="text-xs font-medium text-[#c1cfdc]">
                    Your Email
                  </label>
                  <Input
                    id="contact-email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="mt-1"
                  />
                </div>
              </div>

              <div>
                <p className="text-xs font-medium text-[#c1cfdc] mb-2">Category</p>
                <div className="flex flex-wrap gap-2">
                  {CATEGORIES.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => setCategory(c.id)}
                      className={`rounded-full border px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer ${
                        category === c.id
                          ? "border-[#31b58d] bg-[#153d33] text-[#c7ea63]"
                          : "border-[#3a5068] bg-[#1c3048] text-[#c1cfdc] hover:border-[#526477]"
                      }`}
                    >
                      {c.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label htmlFor="contact-subject" className="text-xs font-medium text-[#c1cfdc]">
                  Subject
                </label>
                <Input
                  id="contact-subject"
                  required
                  minLength={3}
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Short summary of your suggestion or issue"
                  className="mt-1"
                />
              </div>

              <div>
                <label htmlFor="contact-message" className="text-xs font-medium text-[#c1cfdc]">
                  Message
                </label>
                <Textarea
                  id="contact-message"
                  required
                  minLength={10}
                  rows={5}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Describe your idea, feature suggestion, or steps to reproduce the issue…"
                  className="mt-1"
                />
              </div>

              <Button type="submit" disabled={submitting} className="w-full sm:w-auto">
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Sending…
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4" />
                    Send Message
                  </>
                )}
              </Button>
            </form>
          </Card>
        </div>
      </main>

      <footer className="border-t border-[#3a5068]/60 bg-[#102033]">
        <div className="mx-auto flex max-w-[1040px] flex-col items-start justify-between gap-3 px-4 py-6 text-xs text-[#93a7ba] sm:flex-row sm:items-center lg:px-6">
          <p>© 2026 KIVO Intelligence Platform · Developed by <strong className="text-[#c1cfdc]">Parth Ahuja</strong>. All rights reserved.</p>
          <div className="flex flex-wrap gap-4 text-[#c1cfdc]">
            <Link href="/privacy" className="hover:text-white">Privacy</Link>
            <Link href="/terms" className="hover:text-white">Terms</Link>
            <Link href="/security" className="hover:text-white">Security</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
