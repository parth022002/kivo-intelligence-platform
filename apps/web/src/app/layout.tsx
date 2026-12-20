import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { FloatingCopilot } from "@/components/agent/floating-copilot";
import { Providers } from "@/components/providers";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "Kivo | Intelligence Platform",
    template: "%s | Kivo",
  },
  description:
    "Learn. Discover. Understand. One connected workspace for learning, research, data intelligence and case analysis.",
  icons: {
    icon: "/brand/favicon.png",
    apple: "/brand/favicon.png",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-theme="dark" className={inter.variable} suppressHydrationWarning>
      <body className="min-h-screen antialiased">
        <Providers>
          {children}
          <FloatingCopilot />
        </Providers>
      </body>
    </html>
  );
}
