import { NextResponse } from "next/server";
import { createRealtime, rawSql } from "@neon/realtime/server";

export interface PlatformStatusEvent {
  id: string;
  event_type: string;
  status: string;
  created_at: string;
}

function getDatabaseName(databaseUrl: string | undefined): string {
  if (!databaseUrl) return "neondb";
  try {
    const parsed = new URL(databaseUrl);
    return parsed.pathname.replace(/^\//, "") || "neondb";
  } catch {
    return "neondb";
  }
}

/**
 * Seals a read-only, non-PII live SQL query against `platform_status_events`
 * (dedicated non-RLS table). Private tenant tables keep FORCE ROW LEVEL SECURITY
 * enabled per KIVO Security Standard KSS-009–012.
 *
 * NEON_REALTIME_SECRET NEVER leaves the server.
 */
export async function GET() {
  const url = process.env.NEON_REALTIME_URL;
  const secret = process.env.NEON_REALTIME_SECRET;
  if (!url || !secret) {
    return NextResponse.json(
      { configured: false, message: "NEON_REALTIME_URL / NEON_REALTIME_SECRET not set in runtime env." },
      { status: 503 }
    );
  }

  const realtime = createRealtime({
    secret,
    db: getDatabaseName(process.env.DATABASE_URL),
  });

  const query = rawSql<PlatformStatusEvent>(
    "SELECT id, event_type, status, created_at FROM platform_status_events ORDER BY created_at DESC LIMIT 5"
  );

  const sealed = await realtime.seal({ query });
  return NextResponse.json(
    { configured: true, realtimeUrl: url, sealed },
    { headers: { "Cache-Control": "no-store" } }
  );
}
