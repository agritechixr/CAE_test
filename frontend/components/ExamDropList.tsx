"use client";

import type { ReactNode } from "react";
import { useMine } from "@/lib/mine";

export type DropItem = {
  code: string;
  category: string;
  /** Nothing here yet for this exam: listed after the others. */
  empty?: boolean;
  summary: ReactNode;
  body: ReactNode;
};

/**
 * Exams as rows that open like a dropdown. A logged-in student's own exams come first, under
 * "Your exams", with their main exam open; the rest follow by category, exams with nothing yet last.
 * `open` (from ?exam=) opens that exam instead; `openAll` opens every row (while searching).
 */
export default function ExamDropList({ items, open, openAll = false }: { items: DropItem[]; open: string | null; openAll?: boolean }) {
  const mine = useMine();
  const own = new Set(mine?.exams ?? []);
  const first = open ?? (mine?.primary && own.has(mine.primary) ? mine.primary : [...own][0] ?? null);
  const lastIfEmpty = (a: DropItem, b: DropItem) => Number(Boolean(a.empty)) - Number(Boolean(b.empty));

  const groups: [string, DropItem[]][] = [];
  const yours = items.filter((i) => own.has(i.code)).sort(lastIfEmpty);
  if (yours.length) groups.push(["Your exams", yours]);
  for (const i of items.filter((x) => !own.has(x.code))) {
    const title = yours.length ? `Other exams · ${i.category}` : i.category;
    const g = groups.find(([t]) => t === title);
    if (g) g[1].push(i); else groups.push([title, [i]]);
  }
  for (const [, list] of groups) list.sort(lastIfEmpty);

  return (
    <>
      {groups.map(([title, list]) => (
        <section key={title} className="list-group">
          <h2 className="list-group-title">{title}</h2>
          {list.map((i) => (
            // The key changes when the open row is decided, so the row starts open or closed accordingly
            // and the visitor can still open and close it freely afterwards.
            <details key={`${i.code}-${openAll}-${first === i.code}`} id={i.code}
                     className={`exam-drop${i.empty ? " is-empty" : ""}`} open={openAll || first === i.code}>
              <summary>{i.summary}</summary>
              <div className="exam-drop-body">{i.body}</div>
            </details>
          ))}
        </section>
      ))}
    </>
  );
}
