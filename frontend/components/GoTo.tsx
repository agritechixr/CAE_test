"use client";

/** Drop-downs above a long page: pick a paper, topic, chapter or test from a list instead of scrolling. The page
 *  itself stays as it is. An option is another page, or "#id" for a place on this one. */
import { useRouter } from "next/navigation";

export type Pick = { label: string; current?: string; options: { href: string; label: string }[] };

export default function GoTo({ picks }: { picks: Pick[] }) {
  const router = useRouter();
  const go = (href: string) => {
    if (href.startsWith("#")) document.getElementById(href.slice(1))?.scrollIntoView({ behavior: "smooth", block: "start" });
    else if (href) router.push(href);
  };
  const shown = picks.filter((p) => p.options.length > 1);
  if (!shown.length) return null;
  return (
    <div className="go-to">
      {shown.map((p) => (
        <label key={p.label}>
          <span>{p.label}</span>
          <select value={p.current ?? ""} onChange={(e) => go(e.target.value)}>
            {!p.current && <option value="">Choose…</option>}
            {p.options.map((o) => <option key={o.href} value={o.href}>{o.label}</option>)}
          </select>
        </label>
      ))}
    </div>
  );
}
