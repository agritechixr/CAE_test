/**
 * A small drawing for each exam's card: its own colours and a picture of what the exam is about (our own
 * artwork; never an exam body's logo).
 */

type Theme = { from: string; to: string; ink: string; art: string };

const THEMES: Record<string, Theme> = {
  GATE_AG: { from: "#1e3a8a", to: "#3b82f6", ink: "#dbeafe", art: "tractor" },
  ICAR_PG: { from: "#166534", to: "#4ade80", ink: "#dcfce7", art: "wheat" },
  BPSC_AE: { from: "#9a3412", to: "#fb923c", ink: "#ffedd5", art: "canal" },
  RPSC_AE: { from: "#92400e", to: "#fbbf24", ink: "#fef3c7", art: "dunes" },
  UPPSC_AE: { from: "#115e59", to: "#2dd4bf", ink: "#ccfbf1", art: "drop" },
  UPSSSC_JE_AG: { from: "#3730a3", to: "#818cf8", ink: "#e0e7ff", art: "tractor" },
  MPESB_G3_AE: { from: "#7c2d12", to: "#f59e0b", ink: "#fef3c7", art: "gear" },
  NSC_DT_AE: { from: "#065f46", to: "#34d399", ink: "#d1fae5", art: "wheat" },
  OICL_AO_AG: { from: "#1e3a8a", to: "#38bdf8", ink: "#e0f2fe", art: "book" },
  CWC_MT_TECH: { from: "#44403c", to: "#a8a29e", ink: "#f5f5f4", art: "warehouse" },
  ICAR_T3_T4: { from: "#3f6212", to: "#a3e635", ink: "#ecfccb", art: "wheat" },
  BPSC_CCE: { from: "#9f1239", to: "#fb7185", ink: "#ffe4e6", art: "book" },
  UPSC_IES: { from: "#1e293b", to: "#64748b", ink: "#e2e8f0", art: "gear" },
  STATE_AE: { from: "#14532d", to: "#86efac", ink: "#dcfce7", art: "wheat" },
};
const DEFAULT: Theme = { from: "#2f6b3a", to: "#6fbf7d", ink: "#e7f4e9", art: "wheat" };

export const themeOf = (code: string) => THEMES[code] ?? DEFAULT;

/** The picture, drawn in light lines on the card's gradient (drawn in a 120 x 80 box, placed on the right of a 200 x 80 card). */
function Motif({ art, ink }: { art: string; ink: string }) {
  const p = { fill: "none", stroke: ink, strokeWidth: 2.4, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  switch (art) {
    case "tractor":
      return (
        <g {...p}>
          <path d="M34 50V34h22l8 12h14v8" />
          <path d="M40 34v-8h12v8" />
          <circle cx="44" cy="56" r="11" /><circle cx="44" cy="56" r="3" />
          <circle cx="80" cy="60" r="7" /><circle cx="80" cy="60" r="2" />
          <path d="M8 70h104" opacity=".5" />
        </g>
      );
    case "wheat":
      return (
        <g {...p}>
          {[40, 60, 80].map((x, i) => (
            <g key={x} transform={`rotate(${(i - 1) * 12} ${x} 72)`}>
              <path d={`M${x} 72V22`} />
              {[28, 37, 46].map((y) => <path key={y} d={`M${x} ${y + 6}c-6-2-8-7-8-11 5 1 8 4 8 11zM${x} ${y + 6}c6-2 8-7 8-11-5 1-8 4-8 11z`} />)}
            </g>
          ))}
        </g>
      );
    case "canal":
      return (
        <g {...p}>
          <path d="M10 30c10-6 20 6 30 0s20 6 30 0 20 6 30 0 10-3 10-3" />
          <path d="M10 44c10-6 20 6 30 0s20 6 30 0 20 6 30 0 10-3 10-3" opacity=".8" />
          <path d="M10 58c10-6 20 6 30 0s20 6 30 0 20 6 30 0 10-3 10-3" opacity=".6" />
          <path d="M84 14v10M78 18l6 6 6-6" />
        </g>
      );
    case "dunes":
      return (
        <g {...p}>
          <circle cx="86" cy="24" r="9" />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
            <path key={a} d="M86 9v-5" transform={`rotate(${a} 86 24)`} />
          ))}
          <path d="M6 66c16-14 30-14 46 0 14-12 28-16 44-6 8 4 14 6 18 6" />
          <path d="M20 74c14-8 30-8 44 0" opacity=".6" />
        </g>
      );
    case "drop":
      return (
        <g {...p}>
          <path d="M60 12c12 16 20 26 20 38a20 20 0 0 1-40 0c0-12 8-22 20-38z" />
          <path d="M51 52a9 9 0 0 0 9 8" />
          <path d="M14 70c8-4 14 4 22 0M84 70c8-4 14 4 22 0" opacity=".6" />
        </g>
      );
    case "warehouse":
      return (
        <g {...p}>
          <path d="M14 68V38l30-16 30 16v30" />
          <path d="M28 68V50h32v18M28 56h32M28 62h32" />
          <path d="M84 68V30a8 8 0 0 1 16 0v38M84 42h16M84 54h16" />
          <path d="M6 68h108" opacity=".6" />
        </g>
      );
    case "gear":
      return (
        <g {...p}>
          <circle cx="48" cy="42" r="14" /><circle cx="48" cy="42" r="5" />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
            <path key={a} d="M48 24v-6" strokeWidth={5} transform={`rotate(${a} 48 42)`} />
          ))}
          <path d="M72 66l22-22a8 8 0 1 1 6-12l-6 6-5-1-1-5 6-6a8 8 0 0 0-12 6L60 54" />
        </g>
      );
    case "book":
      return (
        <g {...p}>
          <path d="M60 24c-10-6-24-8-36-6v44c12-2 26 0 36 6 10-6 24-8 36-6V18c-12-2-26 0-36 6z" />
          <path d="M60 24v44" />
          <path d="M32 30h18M32 38h18M70 30h18M70 38h18" opacity=".7" />
        </g>
      );
    default:
      return null;
  }
}

/** `wide`: for a long banner (the picture stays its size on the right instead of being blown up). */
export default function ExamArt({ code, label, wide = false }: { code: string; label: string; wide?: boolean }) {
  const w = wide ? 520 : 200;
  const t = themeOf(code);
  const id = `g-${code}`;
  return (
    <svg className="exam-art" viewBox={`0 0 ${w} 80`} role="img" aria-label={label} preserveAspectRatio="xMaxYMid slice">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor={t.from} /><stop offset="1" stopColor={t.to} />
        </linearGradient>
      </defs>
      <rect width={w} height="80" fill={`url(#${id})`} />
      <circle cx={w - 12} cy="8" r="30" fill={t.ink} opacity=".08" />
      <circle cx="20" cy="82" r="26" fill={t.ink} opacity=".08" />
      {/* the picture sits on the right, leaving the left for the exam's name */}
      <g transform={`translate(${w - 116} 4) scale(0.95)`} className="exam-motif"><Motif art={t.art} ink={t.ink} /></g>
    </svg>
  );
}
