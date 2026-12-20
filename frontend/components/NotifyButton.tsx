"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { pushApi } from "@/lib/insights";

type State = "loading" | "unsupported" | "ios-install" | "off" | "on" | "blocked" | "unavailable";

function keyBytes(base64url: string): Uint8Array<ArrayBuffer> {
  const b64 = (base64url + "=".repeat((4 - (base64url.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(b64);
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

async function registration() {
  return (await navigator.serviceWorker.getRegistration()) ?? navigator.serviceWorker.register("/sw.js");
}

/** "Notify me": a phone or browser notification when a new full-length mock or previous-year paper is published
 *  or an official exam notice is approved. Logged-in students hear only about their own exams' tests. */
export default function NotifyButton({ compact = false }: { compact?: boolean }) {
  const [state, setState] = useState<State>("loading");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const supported = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
    if (!supported) {
      const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
      const standalone = window.matchMedia("(display-mode: standalone)").matches;
      setState(ios && !standalone ? "ios-install" : "unsupported");
      return;
    }
    if (Notification.permission === "denied") { setState("blocked"); return; }
    registration().then((reg) => reg.pushManager.getSubscription())
      .then((sub) => setState(sub ? "on" : "off")).catch(() => setState("off"));
  }, []);

  async function turnOn() {
    setBusy(true);
    setError(null);
    try {
      const { key } = await pushApi.key();
      if (!key) { setState("unavailable"); return; }
      const permission = await Notification.requestPermission();
      if (permission !== "granted") { setState(permission === "denied" ? "blocked" : "off"); return; }
      const reg = await registration();
      await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
      await pushApi.subscribe(sub.toJSON());
      setState("on");
    } catch {
      setError("Could not turn on notifications. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function turnOff() {
    setBusy(true);
    try {
      const sub = await (await registration()).pushManager.getSubscription();
      if (sub) { await pushApi.unsubscribe(sub.endpoint).catch(() => undefined); await sub.unsubscribe(); }
      setState("off");
    } finally {
      setBusy(false);
    }
  }

  if (state === "loading" || state === "unsupported" || state === "unavailable") return null;
  return (
    <div className={`notify${compact ? " compact" : ""}`}>
      {state === "on" ? (
        <>
          <span className="notify-on"><Icon name="check" size={16} /> Notifications are on for this device.</span>
          <button type="button" className="linkish small" onClick={turnOff} disabled={busy}>Turn off</button>
        </>
      ) : state === "blocked" ? (
        <span className="muted small">Notifications are blocked for this site. Allow them in your browser&apos;s site
          settings to hear about new tests.</span>
      ) : state === "ios-install" ? (
        <span className="muted small"><Icon name="smartphone" size={16} /> On iPhone: tap Share › <b>Add to Home
          Screen</b>, open the app from there, then turn on notifications.</span>
      ) : (
        <>
          <button type="button" className="button secondary small" onClick={turnOn} disabled={busy}>
            <Icon name="megaphone" size={16} /> {busy ? "Turning on…" : "Notify me of new tests and exam notices"}
          </button>
          {!compact && <span className="muted small">On your phone or computer. No spam: only new full mocks,
            previous-year papers and official exam notices.</span>}
        </>
      )}
      {error && <span className="error small">{error}</span>}
    </div>
  );
}
