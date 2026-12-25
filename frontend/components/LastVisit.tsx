"use client";

/** Where the student was last (exam, paper, group), kept in this browser, so the next visit opens there. */
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { announceAuthChange, auth } from "@/lib/auth";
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

/** "Your paper: ICAR T-3/T-4 › Mains →" (saved on the account), or else "Last time you were on …" (this browser).
 *  Given an exam, it shows only for that exam. */
export function ContinueChip({ code }: { code?: string }) {
  const mine = useMine();
  const [last, setLast] = useState<Last | null>(null);
  useEffect(() => { setLast(read()); }, []);
  const home = mine?.home;
  if (home && (!code || home.path === `/exams/${code}` || home.path.startsWith(`/exams/${code}/`))) {
    return (
      <p className="continue-chip">
        <span className="muted small">Your paper</span>{" "}
        <Link href={home.path}><b>{home.label}</b> →</Link>
      </p>
    );
  }
  if (!last || (code && last.code !== code)) return null;
  return (
    <p className="continue-chip">
      <span className="muted small">Last time you were on</span>{" "}
      <Link href={last.href}><b>{last.label}</b> →</Link>
    </p>
  );
}

/** On a paper's page: keep it as the student's own paper, saved on their account for every device. */
export function MakeMyPaper({ href, label }: { href: string; label: string }) {
  const mine = useMine();
  const pathname = usePathname();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  if (!mine) return null;
  if (!mine.loggedIn) {
    return (
      <p className="my-paper muted small">
        <Link href={`/login?next=${encodeURIComponent(pathname)}`}>Log in</Link> to keep this as your paper.
      </p>
    );
  }
  const isMine = mine.home?.path === href;
  async function change(save: boolean) {
    setBusy(true); setError(false);
    try { await (save ? auth.setHome(href, label) : auth.clearHome()); announceAuthChange(); }
    catch { setError(true); }
    finally { setBusy(false); }
  }
  return (
    <p className="my-paper small">
      {isMine ? (
        <>
          <span className="my-paper-on">★ This is your paper</span>{" "}
          <button type="button" className="link" disabled={busy} onClick={() => change(false)}>Remove</button>
        </>
      ) : (
        <button type="button" className="button small secondary" disabled={busy} onClick={() => change(true)}>
          ☆ Make this my paper
        </button>
      )}
      {error && <span className="error"> Could not save just now. Please try again.</span>}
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
