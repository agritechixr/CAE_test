"use client";

import { useState } from "react";

/** Daily bars for one measure: hover (or tap) a bar for its day and value; a table view sits below. */
export function DailyBars({ data, label, format = (n: number) => n.toLocaleString("en-IN") }: {
  data: { date: string; value: number }[]; label: string; format?: (n: number) => string;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const W = 720, H = 200, top = 16, bottom = 24, left = 8, right = 8;
  const max = Math.max(1, ...data.map((d) => d.value));
  const n = data.length;
  const slot = (W - left - right) / n;
  const bar = Math.max(2, slot - 2); // 2px gap between bars
  const y = (v: number) => top + (H - top - bottom) * (1 - v / max);
  const day = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
  const ticks = n > 1 ? [0, Math.floor((n - 1) / 2), n - 1] : [0];
  const shown = hover ?? null;
  return (
    <figure className="oc-figure">
      <div className="oc-readout" aria-live="polite">
        {shown !== null
          ? <><b>{format(data[shown].value)}</b> <span className="muted">{label.toLowerCase()} on {day(data[shown].date)}</span></>
          : <span className="muted">Hover or tap a bar to see the day. Highest: {format(max === 1 && !data.some((d) => d.value) ? 0 : max)}</span>}
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="oc-svg" role="img" aria-label={`${label} per day`}
           onMouseLeave={() => setHover(null)}>
        {[0.5, 1].map((f) => (
          <line key={f} x1={left} x2={W - right} y1={y(max * f)} y2={y(max * f)} className="oc-grid" />
        ))}
        <text x={W - right} y={y(max) - 4} className="oc-axis" textAnchor="end">{format(max === 1 && !data.some((d) => d.value) ? 0 : max)}</text>
        {data.map((d, i) => {
          const x = left + i * slot + (slot - bar) / 2;
          const h = Math.max(0, H - bottom - y(d.value));
          const r = Math.min(4, bar / 2, h);
          return (
            <g key={d.date} onMouseEnter={() => setHover(i)} onClick={() => setHover(i)}>
              <rect x={left + i * slot} y={top} width={slot} height={H - top - bottom} fill="transparent" />
              {h > 0 && (
                <path className={`oc-bar${hover === i ? " on" : ""}`}
                      d={`M${x},${H - bottom} v${-(h - r)} q0,${-r} ${r},${-r} h${bar - 2 * r} q${r},0 ${r},${r} v${h - r} z`} />
              )}
            </g>
          );
        })}
        <line x1={left} x2={W - right} y1={H - bottom} y2={H - bottom} className="oc-base" />
        {ticks.map((i) => (
          <text key={i} x={left + i * slot + slot / 2} y={H - 6} className="oc-axis"
                textAnchor={i === 0 ? "start" : i === n - 1 ? "end" : "middle"}>{day(data[i].date)}</text>
        ))}
      </svg>
      <details className="oc-table">
        <summary>Show as a table</summary>
        <table className="table small">
          <thead><tr><th>Day</th><th>{label}</th></tr></thead>
          <tbody>{[...data].reverse().map((d) => <tr key={d.date}><td>{day(d.date)}</td><td>{format(d.value)}</td></tr>)}</tbody>
        </table>
      </details>
    </figure>
  );
}

/** Ranked list with a bar for each value (one colour: the bar length carries the meaning). */
export function BarList({ rows, empty = "Nothing yet." }: { rows: { label: React.ReactNode; value: number; note?: string }[]; empty?: string }) {
  if (!rows.length) return <p className="muted small">{empty}</p>;
  const max = Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="oc-list">
      {rows.map((r, i) => (
        <li key={i}>
          <div className="oc-list-head"><span className="oc-list-label">{r.label}</span>
            <b>{r.note ?? r.value.toLocaleString("en-IN")}</b></div>
          <div className="oc-track"><div className="oc-fill" style={{ width: `${(r.value / max) * 100}%` }} /></div>
        </li>
      ))}
    </ul>
  );
}
