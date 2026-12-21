"use client";

/**
 * "Go to" search in the top bar: type a few letters (or "pyq", "gate syllabus", "fees", "bihar mock") and jump
 * straight to the page. Opens with the button, "/" or Ctrl+K. Before typing it shows recent picks, the student's own
 * exams and the main pages. The exam-specific entries are loaded from /search-index the first time it opens.
 */
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { useMine } from "@/lib/mine";
import { DEFAULTS, PAGES, search, type SearchItem } from "@/lib/search";

const RECENT_KEY = "search-recent";
let index: Promise<SearchItem[]> | null = null;
const loadIndex = () => (index ??= fetch("/search-index").then((r) => (r.ok ? r.json() : []))
  .catch(() => { index = null; return []; }));

function recent(): SearchItem[] {
  try { return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]").slice(0, 5); } catch { return []; }
}

/** Any button can open the search: window.dispatchEvent(new Event(OPEN_SEARCH)). */
export const OPEN_SEARCH = "open-site-search";
export const openSearch = () => window.dispatchEvent(new Event(OPEN_SEARCH));

/** The search dialog (one per page). With `button`, also its own "Search /" button. */
export default function SiteSearch({ button = false }: { button?: boolean }) {
  const router = useRouter();
  const pathname = usePathname();
  const mine = useMine();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [items, setItems] = useState<SearchItem[]>([]);
  const [active, setActive] = useState(0);
  const [recents, setRecents] = useState<SearchItem[]>([]);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const onExamScreen = pathname.startsWith("/student/test/");

  const show = useCallback(() => {
    setOpen(true);
    setRecents(recent());
    loadIndex().then(setItems);
  }, []);

  // "/" or Ctrl/Cmd+K opens it anywhere except while typing or on the exam screen.
  useEffect(() => {
    if (onExamScreen) return;
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      const typing = el.closest("input, textarea, select, [contenteditable=true]");
      if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) {
        e.preventDefault();
        show();
      }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener(OPEN_SEARCH, show);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener(OPEN_SEARCH, show); };
  }, [onExamScreen, show]);

  useEffect(() => { setOpen(false); setQ(""); }, [pathname]);
  useEffect(() => { if (open) setTimeout(() => input.current?.focus(), 0); }, [open]);
  useEffect(() => setActive(0), [q]);

  const all = useMemo(() => [...PAGES, ...items], [items]);
  const shown: { label: string; items: SearchItem[] }[] = useMemo(() => {
    if (q.trim()) return [{ label: "", items: search(all, q, 14) }];
    const groups: { label: string; items: SearchItem[] }[] = [];
    if (recents.length) groups.push({ label: "Recent", items: recents });
    const own = (mine?.exams ?? []).flatMap((code) => all.filter((i) => i.h === `/mock-tests/${code}`));
    if (own.length) groups.push({ label: "Your exams", items: own });
    const seen = new Set([...recents, ...own].map((i) => i.h));
    groups.push({ label: "Go to", items: DEFAULTS.map((h) => PAGES.find((p) => p.h === h)!).filter((i) => i && !seen.has(i.h)) });
    return groups;
  }, [q, all, recents, mine?.exams]);
  const flat = shown.flatMap((g) => g.items);

  function go(item: SearchItem) {
    const next = [item, ...recent().filter((r) => r.h !== item.h)].slice(0, 5)
      .map(({ t, s, h, g }) => ({ t, s, h, g }));
    localStorage.setItem(RECENT_KEY, JSON.stringify(next));
    setOpen(false);
    setQ("");
    router.push(item.h);
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const n = flat.length;
      if (!n) return;
      const next = (active + (e.key === "ArrowDown" ? 1 : -1) + n) % n;
      setActive(next);
      list.current?.querySelector(`[data-i="${next}"]`)?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && flat[active]) {
      e.preventDefault();
      go(flat[active]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  if (onExamScreen) return null;
  let n = -1;
  return (
    <>
      {button && (
        <button type="button" className="search-open" onClick={show} aria-haspopup="dialog" title="Search the site (press / )">
          <Icon name="search" size={17} /><span className="search-open-text">Search</span><kbd>/</kbd>
        </button>
      )}
      {open && (
        <div className="search-overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) setOpen(false); }}>
          <div className="search-box" role="dialog" aria-modal="true" aria-label="Search the site">
            <div className="search-input">
              <Icon name="search" size={18} />
              <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKeyDown}
                     placeholder="Search exams, papers, topics…  (e.g. gate pyq)"
                     aria-label="Search" aria-controls="search-results" aria-activedescendant={flat[active] ? `sr-${active}` : undefined}
                     role="combobox" aria-expanded="true" autoComplete="off" spellCheck={false} maxLength={80} />
              <button type="button" className="search-close" onClick={() => setOpen(false)} aria-label="Close"><kbd>Esc</kbd></button>
            </div>
            <ul className="search-results" id="search-results" role="listbox" ref={list}>
              {shown.map((g) => (
                <li key={g.label || "results"} role="presentation">
                  {g.label && <div className="search-group">{g.label === "Recent" && <Icon name="history" size={13} />} {g.label}</div>}
                  <ul role="presentation">
                    {g.items.map((item) => {
                      n += 1;
                      const i = n;
                      return (
                        <li key={`${g.label}${item.h}`} id={`sr-${i}`} data-i={i} role="option" aria-selected={i === active}
                            className={i === active ? "active" : undefined}
                            onMouseMove={() => setActive(i)} onClick={() => go(item)}>
                          <span className="search-title">{item.t}{item.s && <span className="muted small"> {item.s}</span>}</span>
                          <span className="search-tag">{item.g}</span>
                        </li>
                      );
                    })}
                  </ul>
                </li>
              ))}
              {q.trim() && flat.length === 0 && (
                <li className="search-empty muted">
                  {items.length ? <>Nothing found for “{q}”. Try an exam name (gate, icar, bpsc), “pyq”, “syllabus” or a topic.</> : "Loading…"}
                </li>
              )}
            </ul>
            <div className="search-foot muted small"><kbd>↑</kbd><kbd>↓</kbd> to move · <kbd>Enter</kbd> to open · <kbd>Esc</kbd> to close</div>
          </div>
        </div>
      )}
    </>
  );
}
