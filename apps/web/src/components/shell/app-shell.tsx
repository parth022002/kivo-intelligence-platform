"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { type ReactNode, useState } from "react";
import {
  BookOpen,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Compass,
  FolderKanban,
  Home,
  Library,
  LineChart,
  Menu,
  Moon,
  PanelRightClose,
  PanelRightOpen,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Upload,
  X,
} from "lucide-react";
import { AgenticChatPanel } from "@/components/agent/agentic-chat-panel";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";
import { useKivoTheme } from "@/components/providers";
import { Badge } from "@/components/ui/primitives";
import { cn } from "@/lib/utils";

interface NavItem {
  label: string;
  href: string;
  icon: typeof Home;
  badge?: string;
  accent?: string;
  section: "platform" | "studios";
}

const NAV_ITEMS: NavItem[] = [
  { label: "Home", href: "/app", icon: Home, section: "platform" },
  { label: "Agentic AI", href: "/assistant", icon: Sparkles, badge: "RAG", accent: "#c7ea63", section: "platform" },
  { label: "Workspaces", href: "/workspaces", icon: FolderKanban, section: "platform" },
  { label: "Knowledge Vault", href: "/vault", icon: Library, section: "platform" },
  { label: "Learn", href: "/learn", icon: BookOpen, badge: "Live", accent: "#31b58d", section: "studios" },
  { label: "Research", href: "/research", icon: Compass, badge: "Live", accent: "#a6e9d2", section: "studios" },
  { label: "Insight", href: "/insight", icon: LineChart, badge: "Live", accent: "#d5f477", section: "studios" },
  { label: "Case", href: "/case", icon: Briefcase, badge: "Live", accent: "#6dceaa", section: "studios" },
];

export function AppShell({
  title,
  subtitle,
  rightPanel,
  children,
}: {
  title: string;
  subtitle?: string;
  rightPanel?: ReactNode;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const { theme, toggleTheme } = useKivoTheme();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [contextOpen, setContextOpen] = useState(Boolean(rightPanel));
  const [copilotOpen, setCopilotOpen] = useState(false);

  const renderNavContent = (onNavigate?: () => void) => (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center justify-between border-b border-[var(--kivo-border)] px-4">
        <Link href="/" onClick={onNavigate} aria-label="Kivo Home">
          <KivoLogoLockup
            variant={theme === "dark" ? "on-dark" : "on-light"}
            compact={collapsed}
            showDescriptor={false}
          />
        </Link>
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          className="hidden rounded-[6px] p-1 text-[var(--kivo-text-muted)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] lg:inline-flex"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6" aria-label="Main navigation">
        <div className="space-y-1">
          {!collapsed && (
            <p className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--kivo-text-muted)]">
              Platform
            </p>
          )}
          {NAV_ITEMS.filter((i) => i.section === "platform").map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                className={cn(
                  "flex items-center gap-3 rounded-[10px] px-2.5 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)] border border-[var(--kivo-border-strong)]"
                    : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] border border-transparent"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </div>

        <div className="space-y-1">
          {!collapsed && (
            <p className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--kivo-text-muted)]">
              Studios
            </p>
          )}
          {NAV_ITEMS.filter((i) => i.section === "studios").map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                className={cn(
                  "flex items-center justify-between gap-2 rounded-[10px] px-2.5 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)] border border-[var(--kivo-border-strong)]"
                    : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] border border-transparent"
                )}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <Icon
                    className="h-4 w-4 shrink-0"
                    style={{ color: active ? item.accent : undefined }}
                    aria-hidden="true"
                  />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </span>
                {!collapsed && item.badge && (
                  <Badge
                    tone={
                      item.href === "/research"
                        ? "research"
                        : item.href === "/insight"
                        ? "insight"
                        : item.href === "/case"
                        ? "case"
                        : "learn"
                    }
                    className="text-[10px] px-1.5 py-0"
                  >
                    {item.badge}
                  </Badge>
                )}
              </Link>
            );
          })}
        </div>
      </nav>

      <div className="border-t border-[var(--kivo-border)] p-3 space-y-1">
        <Link
          href="/settings"
          onClick={onNavigate}
          className={cn(
            "flex items-center gap-3 rounded-[10px] px-2.5 py-2 text-sm font-medium transition-colors",
            pathname === "/settings"
              ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)] border border-[var(--kivo-border-strong)]"
              : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] border border-transparent"
          )}
        >
          <Settings className="h-4 w-4 shrink-0" aria-hidden="true" />
          {!collapsed && <span>Settings & Privacy</span>}
        </Link>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[var(--kivo-bg)] text-[var(--kivo-text)]">
      {/* Desktop sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)] transition-[width] duration-200 lg:block",
          collapsed ? "w-[72px]" : "w-[248px]"
        )}
      >
        {renderNavContent()}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-[260px] flex-col bg-[var(--kivo-bg-elevated)] border-r border-[var(--kivo-border)]">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-[6px] p-1.5 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)]"
              aria-label="Close navigation menu"
            >
              <X className="h-4 w-4" />
            </button>
            {renderNavContent(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar (64px) */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)]/95 px-4 backdrop-blur lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="inline-flex rounded-[8px] p-2 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold tracking-tight lg:text-lg">
                {title}
              </h1>
              {subtitle && (
                <p className="truncate text-xs text-[var(--kivo-text-muted)]">{subtitle}</p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {pathname !== "/assistant" && (
              <button
                type="button"
                onClick={() => setCopilotOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-[10px] border border-[#31b58d]/50 bg-[#153d33]/80 px-3 py-1.5 text-xs font-semibold text-[#73d7b5] hover:bg-[#153d33] transition-colors cursor-pointer"
              >
                <Sparkles className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
                <span className="hidden sm:inline">Ask Kivo AI</span>
              </button>
            )}
            <Badge tone="learn" className="hidden md:inline-flex">
              <ShieldCheck className="h-3 w-3" aria-hidden="true" />
              POC Mode
            </Badge>
            <Link
              href="/vault"
              className="inline-flex items-center gap-1.5 rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--kivo-text)] hover:bg-[var(--kivo-surface-hover)]"
            >
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Upload</span>
            </Link>
            <button
              type="button"
              onClick={toggleTheme}
              className="inline-flex h-8 w-8 items-center justify-center rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] text-[var(--kivo-text-secondary)] hover:text-[var(--kivo-text)]"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {rightPanel && (
              <button
                type="button"
                onClick={() => setContextOpen((o) => !o)}
                className="hidden xl:inline-flex h-8 w-8 items-center justify-center rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] text-[var(--kivo-text-secondary)] hover:text-[var(--kivo-text)]"
                aria-label={contextOpen ? "Hide context panel" : "Show context panel"}
              >
                {contextOpen ? (
                  <PanelRightClose className="h-4 w-4" />
                ) : (
                  <PanelRightOpen className="h-4 w-4" />
                )}
              </button>
            )}
            <Link
              href="/settings"
              className="rounded-full bg-[#1b9b7a]/20 border border-[#31b58d]/40 px-3 py-1 text-xs font-semibold text-[#73d7b5]"
            >
              POC User
            </Link>
          </div>
        </header>

        {/* Body + optional right context/evidence panel */}
        <div className="flex flex-1 min-h-0">
          <main className="flex-1 min-w-0 px-4 py-6 lg:px-6">
            <div className="mx-auto max-w-[1440px]">{children}</div>
          </main>
          {rightPanel && contextOpen && (
            <aside className="hidden w-[340px] shrink-0 border-l border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)] p-4 overflow-y-auto xl:block">
              {rightPanel}
            </aside>
          )}
        </div>
      </div>

      {/* Global slide-over Agentic RAG Copilot drawer */}
      {copilotOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div
            className="fixed inset-0 bg-black/55 backdrop-blur-[2px]"
            onClick={() => setCopilotOpen(false)}
            aria-hidden="true"
          />
          <aside className="kivo-drawer-panel relative z-10 flex h-full w-full max-w-[460px] flex-col border-l border-[var(--kivo-border-strong)] bg-[var(--kivo-bg-elevated)]">
            <div className="flex items-center justify-between border-b border-[var(--kivo-border)] px-4 py-2.5">
              <Link
                href="/assistant"
                onClick={() => setCopilotOpen(false)}
                className="text-xs font-medium text-[#73d7b5] hover:underline"
              >
                Open full Copilot view →
              </Link>
              <button
                type="button"
                onClick={() => setCopilotOpen(false)}
                aria-label="Close Kivo AI Copilot"
                className="rounded-[8px] p-1.5 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 min-h-0">
              <AgenticChatPanel compact />
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
