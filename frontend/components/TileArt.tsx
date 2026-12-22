/**
 * Drawings for the big tiles of an exam's pages (Syllabus, Tests, and the three kinds of test). Our own flat artwork,
 * coloured by the tile's tone through CSS classes (.ta-*), so each tile keeps its own colour.
 */
export type ArtName = "syllabus" | "tests" | "pyq" | "full" | "chapter";

const line = { fill: "none", strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

function Syllabus() {
  return (
    <>
      <circle className="ta-glow" cx="120" cy="66" r="52" />
      {/* a sprout on the book: agriculture */}
      <path className="ta-leaf" d="M92 34c-2-10 4-18 14-19 1 10-5 18-14 19z" />
      <path className="ta-stroke" {...line} strokeWidth="2" d="M92 34c3-6 7-11 13-16" />
      {/* open book */}
      <path className="ta-page" d="M58 42c20-8 42-8 60 2v60c-18-10-40-10-60-2z" />
      <path className="ta-page" d="M182 42c-20-8-42-8-60 2v60c18-10 40-10 60-2z" />
      <path className="ta-stroke" {...line} strokeWidth="2.4" d="M58 42c20-8 42-8 60 2v60c-18-10-40-10-60-2zM182 42c-20-8-42-8-60 2v60c18-10 40-10 60-2z" />
      <path className="ta-faint" {...line} strokeWidth="3" d="M68 56h38M68 66h32M68 76h38M68 86h26" />
      {/* topic tree on the right page */}
      <path className="ta-stroke" {...line} strokeWidth="2" d="M134 56v32M134 66h10M134 77h10M134 88h10" />
      <circle className="ta-main" cx="134" cy="54" r="4.5" />
      <path className="ta-mainline" {...line} strokeWidth="3" d="M142 54h28" />
      <path className="ta-faint" {...line} strokeWidth="3" d="M149 66h20M149 77h16M149 88h22" />
      {/* bookmark */}
      <path className="ta-warm" d="M164 36h10v26l-5-5-5 5z" />
    </>
  );
}

function Tests() {
  const rows = [48, 62, 76, 90];
  const picked = [1, 3, 0, 2];
  return (
    <>
      <circle className="ta-glow" cx="118" cy="64" r="52" />
      <rect className="ta-page" x="68" y="18" width="92" height="94" rx="7" />
      <rect className="ta-stroke" {...line} strokeWidth="2.4" x="68" y="18" width="92" height="94" rx="7" />
      <rect className="ta-main" x="78" y="27" width="46" height="7" rx="3.5" />
      <path className="ta-faint" {...line} strokeWidth="3" d="M130 30.5h20" />
      {rows.map((y, r) => [86, 101, 116, 131].map((x, c) => (
        c === picked[r]
          ? <circle key={`${r}${c}`} className="ta-main" cx={x} cy={y} r="5" />
          : <circle key={`${r}${c}`} className="ta-stroke" fill="none" strokeWidth="1.8" cx={x} cy={y} r="5" />
      )))}
      {/* pencil */}
      <g transform="rotate(38 176 58)">
        <rect className="ta-warm" x="170" y="22" width="12" height="54" rx="2" />
        <rect className="ta-mainfill" x="170" y="22" width="12" height="8" rx="2" />
        <path className="ta-wood" d="M170 76h12l-6 13z" />
        <path className="ta-ink" d="M174.2 85.2h3.6L176 89z" />
      </g>
      {/* tick badge */}
      <circle className="ta-main" cx="160" cy="98" r="13" />
      <path stroke="#fff" {...line} strokeWidth="3" d="M154 98l4.5 4.5 8-9" />
    </>
  );
}

function Pyq() {
  return (
    <>
      <circle className="ta-glow" cx="120" cy="64" r="52" />
      <rect className="ta-soft" x="64" y="32" width="84" height="80" rx="7" />
      <rect className="ta-page ta-strokeonly" x="74" y="24" width="84" height="82" rx="7" />
      <rect className="ta-page" x="84" y="15" width="86" height="86" rx="7" />
      <rect className="ta-stroke" {...line} strokeWidth="2.4" x="84" y="15" width="86" height="86" rx="7" />
      <rect className="ta-main" x="94" y="25" width="40" height="16" rx="8" />
      <text x="114" y="36.5" textAnchor="middle" className="ta-label">2024</text>
      <path className="ta-faint" {...line} strokeWidth="3" d="M95 52h62M95 63h54M95 74h62M95 85h40" />
      {/* star badge */}
      <circle className="ta-warmfill" cx="168" cy="96" r="14" />
      <path fill="#fff" d="M168 87.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8-4.3-4.1 5.9-.8z" />
    </>
  );
}

function Full() {
  return (
    <>
      <circle className="ta-glow" cx="120" cy="64" r="52" />
      <rect className="ta-page" x="56" y="20" width="80" height="90" rx="7" />
      <rect className="ta-stroke" {...line} strokeWidth="2.4" x="56" y="20" width="80" height="90" rx="7" />
      <rect className="ta-main" x="65" y="29" width="34" height="7" rx="3.5" />
      <path className="ta-faint" {...line} strokeWidth="3" d="M65 48h58M65 58h50M65 68h58M65 78h44M65 88h54M65 98h36" />
      {/* stopwatch */}
      <rect className="ta-mainfill" x="157" y="27" width="10" height="7" rx="2" />
      <circle className="ta-page" cx="162" cy="66" r="30" />
      <circle className="ta-stroke" fill="none" strokeWidth="4" cx="162" cy="66" r="30" />
      <path className="ta-warmline" {...line} strokeWidth="6" d="M162 42a24 24 0 0 1 22.8 31.4" />
      <path className="ta-stroke" {...line} strokeWidth="3" d="M162 66V50M162 66l10 6" />
      <circle className="ta-main" cx="162" cy="66" r="3.5" />
    </>
  );
}

function Chapter() {
  return (
    <>
      <circle className="ta-glow" cx="120" cy="64" r="52" />
      {/* chapter cards */}
      {[30, 52, 74].map((y, i) => (
        <g key={y}>
          <rect className="ta-page" x="50" y={y} width={74 - i * 8} height="16" rx="5" />
          <rect className="ta-stroke" {...line} strokeWidth="2" x="50" y={y} width={74 - i * 8} height="16" rx="5" />
          <rect className="ta-main" x="50" y={y} width="7" height="16" rx="3" />
          <path className="ta-faint" {...line} strokeWidth="3" d={`M64 ${y + 8}h${40 - i * 8}`} />
        </g>
      ))}
      {/* target with an arrow in the middle */}
      <circle className="ta-main" cx="160" cy="68" r="32" />
      <circle className="ta-page" cx="160" cy="68" r="22" />
      <circle className="ta-main" cx="160" cy="68" r="12" />
      <circle className="ta-page" cx="160" cy="68" r="4.5" />
      <path className="ta-ink" {...line} strokeWidth="3" d="M160 68l30-30" />
      <path className="ta-warm" d="M186 34l12-4-4 12-6 2-4-4z" />
    </>
  );
}

const ART: Record<ArtName, () => React.JSX.Element> = { syllabus: Syllabus, tests: Tests, pyq: Pyq, full: Full, chapter: Chapter };

export default function TileArt({ name }: { name: ArtName }) {
  const Art = ART[name];
  return (
    <span className="tile-art" aria-hidden>
      <svg viewBox="40 8 170 110" role="presentation"><Art /></svg>
    </span>
  );
}
