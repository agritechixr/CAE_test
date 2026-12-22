"use client";

/** Where the student was last (exam, paper, group), kept in this browser, so the next visit opens there. */
import Link from "next/link";
import { useEffect, useState } from "react";
import { useMine } from "@/lib/mine";

const KEY = "agri:last-paper";
type Last = { code: string; label: string; href: string };

function read(): Last | null {
  try { return JSON.parse(localStorage.getItem(KEY) ?? "null"); } catch { return null; }
}

/** Put on a paper's pages: remembers it as the place to come back to. */
export function Remember({ code, label, href }: Last) {
  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify({ code, label, href })); } catch { /* private mode */ }
  }, [code, label, href]);
  return null;
}

/** "Continue: ICAR T-3/T-4 › Agriculture →", for the exam given (or any exam when none is given). */
export function ContinueChip({ code }: { code?: string }) {
  const [last, setLast] = useState<Last | null>(null);
  useEffect(() => { setLast(read()); }, []);
  if (!last || (code && last.code !== code)) return null;
  return (
    <p className="continue-chip">
      <span className="muted small">Last time you were on</span>{" "}
      <Link href={last.href}><b>{last.label}</b> →</Link>
    </p>
  );
}

/** "You have taken 3 of 13 tests here" for a signed-in student who has taken any. */
export function Progress({ slugs }: { slugs: string[] }) {
  const mine = useMine();
  if (!mine?.loggedIn || slugs.length === 0) return null;
  const done = slugs.filter((s) => (mine.cards.get(s)?.attempts ?? 0) > 0).length;
  if (done === 0) return null;
  return (
    <div className="progress-line">
      <span className="small">You have taken <b>{done}</b> of {slugs.length} tests here</span>
      <span className="progress-bar" aria-hidden><span style={{ width: `${Math.round((100 * done) / slugs.length)}%` }} /></span>
    </div>
  );
}
