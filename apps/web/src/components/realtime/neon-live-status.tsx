"use client";

import { useEffect, useState } from "react";
import { createRealtimeClient, type SealedLiveQuery } from "@neon/realtime/client";
import { Radio } from "lucide-react";
import { Badge } from "@/components/ui/primitives";

interface PlatformStatusRow {
  id: string;
  event_type: string;
  status: string;
  created_at: string;
}

export function NeonLiveStatus() {
  const [state, setState] = useState<"connecting" | "live" | "unconfigured" | "error">("connecting");
  const [eventCount, setEventCount] = useState<number>(0);

  useEffect(() => {
    let cancelled = false;
    let unsubscribe: (() => void) | undefined;
    let closeClient: (() => void) | undefined;

    void (async () => {
      try {
        const res = await fetch("/api/realtime/status", { cache: "no-store" });
        if (!res.ok) {
          if (!cancelled) setState("unconfigured");
          return;
        }
        const payload = (await res.json()) as {
          configured: boolean;
          realtimeUrl?: string;
          sealed?: SealedLiveQuery<PlatformStatusRow>;
        };
        if (!payload.configured || !payload.realtimeUrl || !payload.sealed || cancelled) {
          if (!cancelled) setState("unconfigured");
          return;
        }

        const client = createRealtimeClient({ url: payload.realtimeUrl });
        closeClient = () => {
          void client.close?.();
        };
        const sub = client.subscribe(payload.sealed);
        unsubscribe = () => {
          sub.unsubscribe();
        };
        sub.onChange(() => {
          if (!cancelled) {
            const snap = sub.getSnapshot();
            setEventCount(snap.data?.length ?? 0);
            setState("live");
          }
        });
        sub.onStateChange((next) => {
          if (cancelled) return;
          if (next.status === "live") setState("live");
          else if (next.status === "error") setState("error");
        });
      } catch {
        if (!cancelled) setState("error");
      }
    })();

    return () => {
      cancelled = true;
      unsubscribe?.();
      closeClient?.();
    };
  }, []);

  if (state === "live") {
    return (
      <Badge tone="learn">
        <Radio className="h-3 w-3" aria-hidden="true" />
        Neon Realtime: Live ({eventCount})
      </Badge>
    );
  }
  if (state === "unconfigured") {
    return <Badge tone="neutral">Neon Realtime: Standby</Badge>;
  }
  if (state === "error") {
    return <Badge tone="warning">Neon Realtime: Offline</Badge>;
  }
  return <Badge tone="neutral">Neon Realtime: Connecting…</Badge>;
}
