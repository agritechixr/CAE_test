"use client";

/**
 * Small single-series SVG charts for results. One hue (categorical slot 1), thin marks,
 * recessive axes, hover tooltips (<title>), and a text label on what matters. Every chart
 * sits next to a table with the same numbers, so nothing depends on colour or hover.
 */

const SERIES = "#257de0";
const SERIES_SOFT = "#a8c9f0";
const AXIS = "#dde3da";
const INK = "#5b6b5e";

/** Score percentage over successive attempts (oldest left). */
export function TrendChart({ points, label }: { points: { label: string; value: number }[]; label: string }) {
  const w = 560, h = 180, left = 36, right = 12, top = 14, bottom = 26;
  const values = points.map((p) => p.value);
  const lo = Math.min(0, ...values), hi = Math.max(100, ...values);
  const x = (i: number) => left + (points.length === 1 ? (w - left - right) / 2 : (i * (w - left - right)) / (points.length - 1));
  const y = (v: number) => top + ((hi - v) * (h - top - bottom)) / (hi - lo || 1);
  const ticks = [lo, ...(lo < 0 ? [0] : []), 50, 100].filter((t, i, a) => a.indexOf(t) === i);
  const last = points[points.length - 1];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="chart" role="img" aria-label={label}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={left} x2={w - right} y1={y(t)} y2={y(t)} stroke={AXIS} strokeWidth={1} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fontSize="11" fill={INK}>{Math.round(t)}%</text>
        </g>
      ))}
      {points.length > 1 && (
        <polyline fill="none" stroke={SERIES} strokeWidth={2} strokeLinejoin="round"
          points={points.map((p, i) => `${x(i)},${y(p.value)}`).join(" ")} />
      )}
      {points.map((p, i) => (
        <g key={i}>
          <circle cx={x(i)} cy={y(p.value)} r={4.5} fill={SERIES} stroke="#fff" strokeWidth={2} />
          {/* Larger invisible target for the tooltip. */}
          <circle cx={x(i)} cy={y(p.value)} r={12} fill="transparent"><title>{`${p.label}: ${p.value}%`}</title></circle>
        </g>
      ))}
      {last && (
        <text x={Math.min(x(points.length - 1), w - right - 4)} y={y(last.value) - 10} textAnchor="end" fontSize="12" fill="#1d2a1f" fontWeight={600}>
          {last.value}%
        </text>
      )}
    </svg>
  );
}

/** How many students scored in each 10% band, with the student's own band labelled. */
export function DistributionChart({ buckets }: { buckets: { from: number; to: number; count: number; mine: boolean }[] }) {
  const w = 560, h = 170, left = 10, right = 10, top = 22, bottom = 26;
  const max = Math.max(1, ...buckets.map((b) => b.count));
  const slot = (w - left - right) / buckets.length;
  const barW = slot - 4; // 2px gap each side
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="chart" role="img" aria-label="Number of students in each score band">
      <line x1={left} x2={w - right} y1={h - bottom} y2={h - bottom} stroke={AXIS} strokeWidth={1} />
      {buckets.map((b, i) => {
        const bh = (b.count / max) * (h - top - bottom);
        const bx = left + i * slot + 2;
        const by = h - bottom - bh;
        return (
          <g key={b.from}>
            {b.count > 0 && (
              <path d={`M${bx},${h - bottom} V${by + 4} Q${bx},${by} ${bx + 4},${by} H${bx + barW - 4} Q${bx + barW},${by} ${bx + barW},${by + 4} V${h - bottom} Z`}
                fill={b.mine ? SERIES : SERIES_SOFT} />
            )}
            <rect x={left + i * slot} y={top - 20} width={slot} height={h - top - bottom + 20} fill="transparent">
              <title>{`${b.from}–${b.to}%: ${b.count} student${b.count === 1 ? "" : "s"}${b.mine ? " (you)" : ""}`}</title>
            </rect>
            {b.mine && <text x={bx + barW / 2} y={by - 6} textAnchor="middle" fontSize="12" fontWeight={600} fill="#1d2a1f">You</text>}
            <text x={bx + barW / 2} y={h - 8} textAnchor="middle" fontSize="10" fill={INK}>{b.from}</text>
          </g>
        );
      })}
    </svg>
  );
}

/** Horizontal bars, 0–100%, one row per subject; the value is printed at the bar end. */
export function PercentBars({ rows, label }: { rows: { name: string; value: number | null; note?: string }[]; label: string }) {
  return (
    <div className="pbars" role="img" aria-label={label}>
      {rows.map((r) => (
        <div className="pbar" key={r.name} title={`${r.name}: ${r.value == null ? "not attempted" : `${r.value}%`}`}>
          <span className="pbar-name">{r.name}</span>
          <span className="pbar-track">
            {r.value != null && r.value > 0 && <span className="pbar-fill" style={{ width: `${Math.min(100, r.value)}%`, background: SERIES }} />}
          </span>
          <span className="pbar-value">{r.value == null ? "—" : `${r.value}%`}{r.note && <span className="muted"> {r.note}</span>}</span>
        </div>
      ))}
    </div>
  );
}
