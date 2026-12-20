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
  Mail,
  Menu,
  Moon,
  PanelRightClose,
  PanelRightOpen,
  Settings,
  Sparkles,
  Sun,
  Upload,
  X,
} from "lucide-react";
import { KivoLogoLockup } from "@/components/brand/kivo-logo";
import { useKivoTheme } from "@/components/providers";
import { cn } from "@/lib/utils";

interface NavItem {
  label: string;
  href: string;
  icon: typeof Home;
  dotColor?: string;
  section: "workspace" | "studios";
}

const NAV_ITEMS: NavItem[] = [
  { label: "Home", href: "/app", icon: Home, section: "workspace" },
  { label: "Agentic AI", href: "/assistant", icon: Sparkles, dotColor: "#c7ea63", section: "workspace" },
  { label: "Workspaces", href: "/workspaces", icon: FolderKanban, section: "workspace" },
  { label: "Knowledge Vault", href: "/vault", icon: Library, section: "workspace" },
  { label: "Learn", href: "/learn", icon: BookOpen, dotColor: "#31b58d", section: "studios" },
  { label: "Research", href: "/research", icon: Compass, dotColor: "#a6e9d2", section: "studios" },
  { label: "Insight", href: "/insight", icon: LineChart, dotColor: "#d5f477", section: "studios" },
  { label: "Case", href: "/case", icon: Briefcase, dotColor: "#6dceaa", section: "studios" },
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

  const renderNavLink = (item: NavItem, onNavigate?: () => void) => {
    const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
    const Icon = item.icon;
    return (
      <Link
        key={item.href}
        href={item.href}
        onClick={onNavigate}
        className={cn(
          "flex items-center justify-between gap-2 rounded-[8px] px-2.5 py-1.5 text-[13px] font-medium transition-colors",
          active
            ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)]"
            : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)]"
        )}
      >
        <span className="flex items-center gap-2.5 min-w-0">
          <Icon
            className="h-4 w-4 shrink-0"
            style={{ color: active && item.dotColor ? item.dotColor : undefined }}
            aria-hidden="true"
          />
          {!collapsed && <span className="truncate">{item.label}</span>}
        </span>
        {!collapsed && item.dotColor && active && (
          <span
            className="h-1.5 w-1.5 rounded-full shrink-0"
            style={{ backgroundColor: item.dotColor }}
            aria-hidden="true"
          />
        )}
      </Link>
    );
  };

  const renderNavContent = (onNavigate?: () => void) => (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center justify-between border-b border-[var(--kivo-border)] px-3.5">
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
          className="hidden rounded-[6px] p-1 text-[var(--kivo-text-muted)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] lg:inline-flex cursor-pointer"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-4 space-y-5" aria-label="Main navigation">
        <div className="space-y-0.5">
          {!collapsed && (
            <p className="px-2.5 pb-1.5 text-[11px] font-medium text-[var(--kivo-text-muted)]">
              Workspace
            </p>
          )}
          {NAV_ITEMS.filter((i) => i.section === "workspace").map((item) =>
            renderNavLink(item, onNavigate)
          )}
        </div>

        <div className="space-y-0.5">
          {!collapsed && (
            <p className="px-2.5 pb-1.5 text-[11px] font-medium text-[var(--kivo-text-muted)]">
              Studios
            </p>
          )}
          {NAV_ITEMS.filter((i) => i.section === "studios").map((item) =>
            renderNavLink(item, onNavigate)
          )}
        </div>
      </nav>

      <div className="border-t border-[var(--kivo-border)] p-2.5 space-y-0.5">
        <Link
          href="/contact"
          onClick={onNavigate}
          className={cn(
            "flex items-center gap-2.5 rounded-[8px] px-2.5 py-1.5 text-[13px] font-medium transition-colors",
            pathname === "/contact"
              ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)]"
              : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)]"
          )}
        >
          <Mail className="h-4 w-4 shrink-0" aria-hidden="true" />
          {!collapsed && <span>Contact</span>}
        </Link>
        <Link
          href="/settings"
          onClick={onNavigate}
          className={cn(
            "flex items-center gap-2.5 rounded-[8px] px-2.5 py-1.5 text-[13px] font-medium transition-colors",
            pathname === "/settings"
              ? "bg-[var(--kivo-surface)] text-[var(--kivo-text)]"
              : "text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)]"
          )}
        >
          <Settings className="h-4 w-4 shrink-0" aria-hidden="true" />
          {!collapsed && <span>Settings</span>}
        </Link>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[var(--kivo-bg)] text-[var(--kivo-text)]">
      {/* Slim desktop sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)] transition-[width] duration-200 lg:block",
          collapsed ? "w-[64px]" : "w-[228px]"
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
          <aside className="relative z-10 flex w-[248px] flex-col border-r border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)]">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-2.5 top-3 rounded-[6px] p-1.5 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)]"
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
        {/* Slim 56px sticky top bar */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-[var(--kivo-border)] bg-[var(--kivo-bg)]/90 px-4 backdrop-blur-md lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="inline-flex rounded-[8px] p-1.5 text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex min-w-0 items-baseline gap-2.5">
              <h1 className="truncate text-sm font-semibold tracking-[-0.01em] sm:text-[15px]">
                {title}
              </h1>
              {subtitle && (
                <p className="hidden truncate text-xs text-[var(--kivo-text-muted)] md:block">
                  {subtitle}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            {pathname !== "/assistant" && (
              <button
                type="button"
                onClick={() => window.dispatchEvent(new Event("kivo:open-copilot"))}
                className="inline-flex h-8 items-center gap-1.5 rounded-[8px] border border-[var(--kivo-border-strong)] px-2.5 text-xs font-medium text-[var(--kivo-text)] hover:bg-[var(--kivo-surface-alt)] transition-colors cursor-pointer"
              >
                <Sparkles className="h-3.5 w-3.5 text-[#c7ea63]" aria-hidden="true" />
                <span className="hidden sm:inline">Ask AI</span>
              </button>
            )}
            <Link
              href="/vault"
              aria-label="Upload to Knowledge Vault"
              className="inline-flex h-8 items-center gap-1.5 rounded-[8px] border border-[var(--kivo-border)] px-2.5 text-xs font-medium text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] transition-colors"
            >
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Upload</span>
            </Link>
            <button
              type="button"
              onClick={toggleTheme}
              className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] border border-[var(--kivo-border)] text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] transition-colors cursor-pointer"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
            >
              {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            </button>
            {rightPanel && (
              <button
                type="button"
                onClick={() => setContextOpen((o) => !o)}
                className="hidden xl:inline-flex h-8 w-8 items-center justify-center rounded-[8px] border border-[var(--kivo-border)] text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] transition-colors cursor-pointer"
                aria-label={contextOpen ? "Hide context panel" : "Show context panel"}
              >
                {contextOpen ? (
                  <PanelRightClose className="h-3.5 w-3.5" />
                ) : (
                  <PanelRightOpen className="h-3.5 w-3.5" />
                )}
              </button>
            )}
          </div>
        </header>

        {/* Body + optional right context/evidence panel */}
        <div className="flex flex-1 min-h-0">
          <main className="flex-1 min-w-0 px-4 py-7 lg:px-8 flex flex-col">
            <div className="mx-auto w-full max-w-[1320px] flex-1">{children}</div>
            <footer className="mx-auto mt-12 flex w-full max-w-[1320px] flex-wrap items-center justify-between gap-2 border-t border-[var(--kivo-border)] pt-4 text-[11px] text-[var(--kivo-text-muted)]">
              <p>
                © 2026 KIVO Intelligence Platform · Developed by{" "}
                <strong className="font-medium text-[var(--kivo-text-secondary)]">Parth Ahuja</strong>. All rights reserved.
              </p>
              <div className="flex flex-wrap gap-4">
                <Link href="/contact" className="hover:text-[var(--kivo-text)] transition-colors">Contact</Link>
                <Link href="/privacy" className="hover:text-[var(--kivo-text)] transition-colors">Privacy</Link>
                <Link href="/terms" className="hover:text-[var(--kivo-text)] transition-colors">Terms</Link>
              </div>
            </footer>
          </main>
          {rightPanel && contextOpen && (
            <aside className="hidden w-[320px] shrink-0 border-l border-[var(--kivo-border)] bg-[var(--kivo-bg-elevated)] p-4 overflow-y-auto xl:block">
              {rightPanel}
            </aside>
          )}
        </div>
      </div>
    </div>
  );
}
