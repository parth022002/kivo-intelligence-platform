import Image from "next/image";

/** Geometric vector recreation matching the supplied KIVO four-petal mark (Brand Guidelines v1.0 §04). */
export function KivoMark({
  size = 32,
  diamondColor = "#F1F8E9",
  className = "",
}: {
  size?: number;
  diamondColor?: string;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Top petal — Teal */}
      <path d="M32 26 C26 19, 21 15, 21 9.5 C21 4.2, 25.9 0, 32 0 C38.1 0, 43 4.2, 43 9.5 C43 15, 38 19, 32 26 Z" fill="#1B9B7A" />
      {/* Right petal — Citrus Lime */}
      <path d="M38 32 C45 26, 49 21, 54.5 21 C59.8 21, 64 25.9, 64 32 C64 38.1, 59.8 43, 54.5 43 C49 43, 45 38, 38 32 Z" fill="#C7EA63" />
      {/* Bottom petal — Deep Green */}
      <path d="M32 38 C38 45, 43 49, 43 54.5 C43 59.8, 38.1 64, 32 64 C25.9 64, 21 59.8, 21 54.5 C21 49, 26 45, 32 38 Z" fill="#31B58D" />
      {/* Left petal — Mint */}
      <path d="M26 32 C19 38, 15 43, 9.5 43 C4.2 43, 0 38.1, 0 32 C0 25.9, 4.2 21, 9.5 21 C15 21, 19 26, 26 32 Z" fill="#73D7B5" />
      {/* Central diamond — shared knowledge core */}
      <polygon points="32,26 38,32 32,38 26,32" fill={diamondColor} />
    </svg>
  );
}

export function KivoLogoLockup({
  variant = "on-dark",
  showDescriptor = true,
  compact = false,
}: {
  variant?: "on-dark" | "on-light";
  showDescriptor?: boolean;
  compact?: boolean;
}) {
  if (variant === "on-light" && !compact) {
    return (
      <Image
        src="/brand/kivo-logo-primary.png"
        alt="Kivo — Intelligence Platform"
        width={190}
        height={42}
        className="h-9 w-auto object-contain"
        priority
      />
    );
  }
  const textColor = variant === "on-dark" ? "text-white" : "text-[#153D33]";
  const subColor = variant === "on-dark" ? "text-[#C1CFDC]" : "text-[#617A70]";
  const diamond = variant === "on-dark" ? "#F1F8E9" : "#153D33";

  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <KivoMark size={compact ? 28 : 34} diamondColor={diamond} />
      {!compact && (
        <span className="flex flex-col leading-none">
          <span className={`text-xl font-bold tracking-tight ${textColor}`}>kivo</span>
          {showDescriptor && (
            <span className={`mt-0.5 text-[9px] font-semibold uppercase tracking-[0.2em] ${subColor}`}>
              Intelligence Platform
            </span>
          )}
        </span>
      )}
    </span>
  );
}
