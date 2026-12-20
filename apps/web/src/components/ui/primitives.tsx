import {
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
  type TextareaHTMLAttributes,
} from "react";
import { AlertTriangle, CheckCircle2, Clock, HelpCircle, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "lg";

export function Button({
  variant = "primary",
  size = "md",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
}) {
  const variantClasses: Record<ButtonVariant, string> = {
    primary:
      "bg-[var(--kivo-primary-bg)] text-[var(--kivo-primary-text)] hover:bg-[var(--kivo-primary-hover)] font-semibold border border-transparent",
    secondary:
      "bg-[var(--kivo-surface-alt)] text-[var(--kivo-text)] border border-[var(--kivo-border-strong)] hover:bg-[var(--kivo-surface-hover)] font-medium",
    ghost:
      "bg-transparent text-[var(--kivo-text-secondary)] hover:bg-[var(--kivo-surface-alt)] hover:text-[var(--kivo-text)] font-medium border border-transparent",
    danger:
      "bg-red-600 text-white hover:bg-red-700 font-semibold border border-transparent",
  };
  const sizeClasses: Record<ButtonSize, string> = {
    sm: "px-3 py-1.5 text-xs rounded-[6px] gap-1.5",
    md: "px-4 py-2 text-sm rounded-[10px] gap-2",
    lg: "px-5 py-2.5 text-sm rounded-[10px] gap-2",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed",
        variantClasses[variant],
        sizeClasses[size],
        className
      )}
      {...props}
    />
  );
}

export function Input({
  className,
  ...props
}: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3.5 py-2 text-sm text-[var(--kivo-text)] placeholder:text-[var(--kivo-text-muted)] transition-colors",
        className
      )}
      {...props}
    />
  );
}

export function Textarea({
  className,
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-[10px] border border-[var(--kivo-border-strong)] bg-[var(--kivo-surface-alt)] px-3.5 py-2 text-sm text-[var(--kivo-text)] placeholder:text-[var(--kivo-text-muted)] transition-colors",
        className
      )}
      {...props}
    />
  );
}

export function Card({
  className,
  children,
}: {
  className?: string;
  children: ReactNode;
}) {
  return <div className={cn("kivo-card p-5", className)}>{children}</div>;
}

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: "neutral" | "learn" | "research" | "insight" | "case" | "warning" | "danger" | "lime";
  className?: string;
}) {
  const tones: Record<string, string> = {
    neutral: "bg-[var(--kivo-surface-alt)] text-[var(--kivo-text-secondary)] border-[var(--kivo-border)]",
    learn: "bg-[#31b58d]/15 text-[#73d7b5] border-[#31b58d]/40",
    research: "bg-[#a6e9d2]/15 text-[#a6e9d2] border-[#a6e9d2]/40",
    insight: "bg-[#d5f477]/15 text-[#d5f477] border-[#d5f477]/40",
    case: "bg-[#6dceaa]/15 text-[#6dceaa] border-[#6dceaa]/40",
    warning: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    danger: "bg-red-500/15 text-red-300 border-red-500/40",
    lime: "bg-[#c7ea63] text-[#153d33] border-transparent font-semibold",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap",
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

/** Accessible status badge pairing icon + label (never hue alone — Brand Guidelines §13). */
export function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase();
  if (s === "ready" || s === "completed" || s === "approved" || s === "directly_supported") {
    return (
      <Badge tone="learn">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        {status.replaceAll("_", " ")}
      </Badge>
    );
  }
  if (s === "partial" || s === "partially_supported" || s === "provisional" || s === "needs_review") {
    return (
      <Badge tone="warning">
        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
        {status.replaceAll("_", " ")}
      </Badge>
    );
  }
  if (s === "failed" || s === "quarantined" || s === "conflicting" || s === "rejected") {
    return (
      <Badge tone="danger">
        <XCircle className="h-3 w-3" aria-hidden="true" />
        {status.replaceAll("_", " ")}
      </Badge>
    );
  }
  if (s === "queued" || s === "processing" || s === "verifying" || s === "pending_upload") {
    return (
      <Badge tone="neutral">
        <Clock className="h-3 w-3" aria-hidden="true" />
        {status.replaceAll("_", " ")}
      </Badge>
    );
  }
  return (
    <Badge tone="neutral">
      <HelpCircle className="h-3 w-3" aria-hidden="true" />
      {status.replaceAll("_", " ")}
    </Badge>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="kivo-card-alt flex flex-col items-center justify-center px-6 py-12 text-center">
      <div className="mb-3 rounded-xl bg-[var(--kivo-surface)] p-3 text-[var(--kivo-teal-bright)] border border-[var(--kivo-border)]">
        {icon}
      </div>
      <h3 className="text-base font-semibold text-[var(--kivo-text)]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[var(--kivo-text-secondary)]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
