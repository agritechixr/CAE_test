import type { PublicTest } from "@/lib/api";

export function paperLabel(t: PublicTest) {
  const part = t.title.match(/Paper\s+([IVX]+|\d+)\b/);
  if (part) return `Paper ${part[1]}`;
  const shift = t.title.match(/\(shift\s+(\d+)\)/i);
  return shift ? `Shift ${shift[1]}` : "Full paper";
}

/** A test's title without its exam's name, for use inside that exam's own list: "Full mock test 7". */
export function shortTitle(title: string, examNames: string[]) {
  let s = title;
  for (const n of examNames.filter(Boolean).sort((a, b) => b.length - a.length)) {
    const esc = n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    s = s.replace(new RegExp(`\\(\\s*${esc}\\s*\\)`, "gi"), "").replace(new RegExp(esc, "gi"), "");
  }
  s = s.replace(/\s{2,}/g, " ").replace(/^[\s·:–-]+|[\s·:–-]+$/g, "");
  return s ? s[0].toUpperCase() + s.slice(1) : title;
}

/** Natural order: "mock test 2" before "mock test 10". */
export const natural = (a: PublicTest, b: PublicTest) => a.title.localeCompare(b.title, undefined, { numeric: true });

/** Group by a key, keeping first-seen order. */
export function groupBy<T>(list: T[], key: (x: T) => string): [string, T[]][] {
  const out = new Map<string, T[]>();
  for (const x of list) out.set(key(x), [...(out.get(key(x)) ?? []), x]);
  return [...out.entries()];
}
