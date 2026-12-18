"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** Exam screen rules: full screen, and no copying, text selection, right-click or printing.
 *  Trying one of them (or leaving full screen or the page) shows a warning at the top. Nothing is recorded:
 *  a browser cannot really prevent copying, so this only discourages it. */

type WebkitDoc = Document & { webkitFullscreenElement?: Element | null; webkitFullscreenEnabled?: boolean; webkitExitFullscreen?: () => void };
type WebkitEl = HTMLElement & { webkitRequestFullscreen?: () => void };

const fullscreenSupported = () => {
  const d = document as WebkitDoc;
  return !!(d.fullscreenEnabled || d.webkitFullscreenEnabled);
};
const inFullscreen = () => {
  const d = document as WebkitDoc;
  return !!(d.fullscreenElement || d.webkitFullscreenElement);
};

/** Enter full screen. Browsers allow it only inside a click or key press. */
export function enterFullscreen() {
  if (typeof document === "undefined" || inFullscreen() || !fullscreenSupported()) return;
  const el = document.documentElement as WebkitEl;
  try {
    if (el.requestFullscreen) el.requestFullscreen({ navigationUI: "hide" }).catch(() => {});
    else el.webkitRequestFullscreen?.();
  } catch { /* refused: the exam screen asks again */ }
}

function leaveFullscreen() {
  if (!inFullscreen()) return;
  const d = document as WebkitDoc;
  try {
    if (d.exitFullscreen) d.exitFullscreen().catch(() => {});
    else d.webkitExitFullscreen?.();
  } catch { /* ignore */ }
}

const typing = (t: EventTarget | null) => t instanceof HTMLInputElement || t instanceof HTMLTextAreaElement;
const BLOCKED_KEYS: Record<string, string> = {
  c: "Copying is not allowed during the test.",
  x: "Copying is not allowed during the test.",
  a: "Selecting text is not allowed during the test.",
  p: "Printing is not allowed during the test.",
  s: "Saving the page is not allowed during the test.",
  u: "Viewing the page source is not allowed during the test.",
};

export default function ExamGuard({ active }: { active: boolean }) {
  const [warning, setWarning] = useState<string | null>(null);
  const [needFull, setNeedFull] = useState(false);
  const hide = useRef<number | undefined>(undefined);

  const warn = useCallback((text: string) => {
    setWarning(text);
    window.clearTimeout(hide.current);
    hide.current = window.setTimeout(() => setWarning(null), 5000);
  }, []);

  useEffect(() => {
    if (!active) return;
    document.body.classList.add("exam-locked");

    const copy = (e: ClipboardEvent) => { e.preventDefault(); warn("Copying is not allowed during the test."); };
    const menu = (e: MouseEvent) => { e.preventDefault(); warn("Right-click is turned off during the test."); };
    const drag = (e: DragEvent) => { if (!typing(e.target)) { e.preventDefault(); warn("Dragging text is not allowed during the test."); } };
    const selectStart = (e: Event) => { if (!typing(e.target)) e.preventDefault(); };
    const keys = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && BLOCKED_KEYS[k]) {
        if (k === "a" && typing(e.target)) return; // select all inside the answer box is harmless
        e.preventDefault();
        warn(BLOCKED_KEYS[k]);
      } else if (e.key === "F12" || ((e.ctrlKey || e.metaKey) && e.shiftKey && ["i", "j", "c"].includes(k))) {
        e.preventDefault();
        warn("Developer tools are not allowed during the test.");
      }
    };
    const printKey = (e: KeyboardEvent) => { if (e.key === "PrintScreen") warn("Screenshots are not allowed during the test."); };
    // Pressing and dragging over the paper is an attempt to select text (the selection itself is turned off).
    let down: { x: number; y: number; warned: boolean } | null = null;
    const mouseDown = (e: MouseEvent) => {
      const t = e.target as HTMLElement | null;
      if (e.button !== 0 || !t || typing(t) || t.closest("button, a, input, label, select")) { down = null; return; }
      if (e.offsetX >= t.clientWidth || e.offsetY >= t.clientHeight) { down = null; return; } // a scrollbar
      down = { x: e.clientX, y: e.clientY, warned: false };
    };
    const mouseMove = (e: MouseEvent) => {
      if (!down || down.warned || !(e.buttons & 1)) return;
      if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 24) {
        down.warned = true;
        warn("Selecting text is not allowed during the test.");
      }
    };
    const mouseUp = () => { down = null; };
    const selection = () => {
      const sel = document.getSelection();
      if (sel && !sel.isCollapsed && !typing(document.activeElement)) sel.removeAllRanges();
    };
    const fullChange = () => {
      if (inFullscreen()) { setNeedFull(false); return; }
      setNeedFull(true);
      warn("You left full screen. Go back to full screen to continue the test.");
    };
    const visibility = () => {
      if (document.visibilityState === "visible") warn("You left the test screen. Stay on this page until you submit.");
    };
    const beforePrint = () => warn("Printing is not allowed during the test.");

    document.addEventListener("copy", copy);
    document.addEventListener("cut", copy);
    document.addEventListener("contextmenu", menu);
    document.addEventListener("dragstart", drag);
    document.addEventListener("selectstart", selectStart);
    document.addEventListener("keydown", keys);
    document.addEventListener("keyup", printKey);
    document.addEventListener("mousedown", mouseDown);
    document.addEventListener("mousemove", mouseMove);
    document.addEventListener("mouseup", mouseUp);
    document.addEventListener("selectionchange", selection);
    document.addEventListener("fullscreenchange", fullChange);
    document.addEventListener("webkitfullscreenchange", fullChange);
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("beforeprint", beforePrint);
    if (fullscreenSupported() && !inFullscreen()) setNeedFull(true);

    return () => {
      document.body.classList.remove("exam-locked");
      document.removeEventListener("copy", copy);
      document.removeEventListener("cut", copy);
      document.removeEventListener("contextmenu", menu);
      document.removeEventListener("dragstart", drag);
      document.removeEventListener("selectstart", selectStart);
      document.removeEventListener("keydown", keys);
      document.removeEventListener("keyup", printKey);
      document.removeEventListener("mousedown", mouseDown);
      document.removeEventListener("mousemove", mouseMove);
      document.removeEventListener("mouseup", mouseUp);
      document.removeEventListener("selectionchange", selection);
      document.removeEventListener("fullscreenchange", fullChange);
      document.removeEventListener("webkitfullscreenchange", fullChange);
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("beforeprint", beforePrint);
      window.clearTimeout(hide.current);
      leaveFullscreen(); // the test is over (or the page was left)
    };
  }, [active, warn]);

  if (!active) return null;
  return (
    <>
      {warning && (
        <div className="exam-warning" role="alert">
          <span aria-hidden="true">⚠️</span> {warning}
          <button type="button" aria-label="Close the warning" onClick={() => setWarning(null)}>×</button>
        </div>
      )}
      {needFull && (
        <div className="modal-backdrop exam-fullscreen-ask" role="dialog" aria-modal="true" aria-labelledby="full-title">
          <div className="modal">
            <h2 id="full-title">This test runs in full screen</h2>
            <p>Enter full screen to continue. Your timer keeps running and your answers are kept.</p>
            <div className="actions">
              <button type="button" className="button" autoFocus onClick={() => enterFullscreen()}>Enter full screen</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
