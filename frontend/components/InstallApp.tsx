"use client";

import { useEffect, useSyncExternalStore } from "react";
import Icon from "@/components/Icon";

type InstallPrompt = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

// The browser offers the install once per page load, so it is kept here: the menu is taken away on the test
// screen and comes back after it.
let offer: InstallPrompt | null = null;
const watchers = new Set<() => void>();
const set = (next: InstallPrompt | null) => { offer = next; watchers.forEach((w) => w()); };
if (typeof window !== "undefined") {
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); set(e as InstallPrompt); });
  window.addEventListener("appinstalled", () => set(null));
}
const watch = (w: () => void) => { watchers.add(w); return () => { watchers.delete(w); }; };

async function install() {
  const o = offer;
  if (!o) return;
  await o.prompt();
  await o.userChoice.catch(() => undefined);
  set(null);
}

/** "Install app", only where the browser allows it (Chrome, Edge, Android): a row in the menu, a small button in the phone's top bar. */
export function InstallButton({ bar = false }: { bar?: boolean }) {
  const ready = useSyncExternalStore(watch, () => offer !== null, () => false);
  if (!ready) return null;
  return (
    <button type="button" className={bar ? "install-bar button small" : "side-link"} onClick={install} title="Install app">
      <Icon name="smartphone" size={bar ? 16 : 18} /><span>{bar ? "Install" : "Install app"}</span>
    </button>
  );
}

/** Registers the service worker, which the browser needs before it offers the install. */
export default function InstallApp() {
  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  }, []);
  return null;
}
