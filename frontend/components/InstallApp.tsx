"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";

type InstallPrompt = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

/** Registers the service worker, and offers "Install app" where the browser allows it (Chrome, Edge, Android). */
export default function InstallApp() {
  const [prompt, setPrompt] = useState<InstallPrompt | null>(null);

  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
    const onPrompt = (e: Event) => { e.preventDefault(); setPrompt(e as InstallPrompt); };
    const onInstalled = () => setPrompt(null);
    window.addEventListener("beforeinstallprompt", onPrompt);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (!prompt) return null;
  return (
    <button type="button" className="install-app button small" onClick={async () => {
      await prompt.prompt();
      await prompt.userChoice.catch(() => undefined);
      setPrompt(null);
    }}>
      <Icon name="smartphone" size={17} /> Install app
    </button>
  );
}
