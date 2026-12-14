"use client";
/* On free hosting the API sleeps after a quiet spell and needs about a minute to start.
   This checks /api/health once per visit; if the API doesn't answer quickly, it shows a
   short "starting" screen, keeps checking, and reloads the page once the API is up. */
import { useEffect, useState } from "react";

const CHECKED_KEY = "cos-api-awake-at";
const RECHECK_AFTER_MS = 10 * 60 * 1000;
const GIVE_UP_AFTER_S = 240;

async function healthy(timeoutMs: number): Promise<boolean> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const res = await fetch("/api/health", { cache: "no-store", signal: ctl.signal });
    if (!res.ok) return false;
    const body = await res.json().catch(() => null);
    return Boolean(body?.ok);
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

function recentlyAwake(): boolean {
  try {
    const at = Number(sessionStorage.getItem(CHECKED_KEY) || 0);
    return Date.now() - at < RECHECK_AFTER_MS;
  } catch {
    return false;
  }
}

function markAwake() {
  try { sessionStorage.setItem(CHECKED_KEY, String(Date.now())); } catch { /* storage unavailable */ }
}

export function WakeGate() {
  const [waking, setWaking] = useState(false);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    if (recentlyAwake()) return;
    let stopped = false;
    const started = Date.now();
    let tick: ReturnType<typeof setInterval> | undefined;

    (async () => {
      if (await healthy(2500)) { markAwake(); return; }
      if (stopped) return;
      setWaking(true);
      tick = setInterval(() => setSeconds(Math.round((Date.now() - started) / 1000)), 1000);
      while (!stopped && (Date.now() - started) / 1000 < GIVE_UP_AFTER_S) {
        if (await healthy(20000)) {
          markAwake();
          window.location.reload();
          return;
        }
        await new Promise((r) => setTimeout(r, 4000));
      }
    })();

    return () => { stopped = true; if (tick) clearInterval(tick); };
  }, []);

  if (!waking) return null;
  const gaveUp = seconds >= GIVE_UP_AFTER_S;
  return (
    <div className="wake" role="status" aria-live="polite">
      <div className="wake-card">
        <h2>{gaveUp ? "The server is taking longer than usual" : "Starting Campus OS"}</h2>
        {gaveUp ? (
          <p>Please reload this page in a minute.</p>
        ) : (
          <>
            <p>This demo runs on free hosting, which pauses the server when nobody has used it for a while. It is starting up now and usually takes about a minute. The page will open by itself.</p>
            <div className="wake-bar" aria-hidden="true"><span style={{ width: `${Math.min(95, (seconds / 75) * 100)}%` }} /></div>
            <p className="muted">{seconds}s</p>
          </>
        )}
      </div>
    </div>
  );
}
