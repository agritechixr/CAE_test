/** Home page picture: a drawn preview of the site's own test screen (a question with options, the timer, the
 *  question palette) and a result card, so visitors see what they get. Inline SVG: loads instantly and stays sharp.
 *  Decorative: hidden from screen readers. */
const ACCENT = "#2f6b3a";
const LINE = "#dde3da";
const MUTED = "#5b6b5e";
const INK = "#1d2a1f";
const SOFT = "#eef5ef";

// Palette states for questions 1-20, as in the real test screen.
const STATE: Record<number, "ans" | "mark" | "skip"> = {
  1: "ans", 2: "ans", 3: "ans", 4: "skip", 5: "ans", 6: "ans", 7: "mark", 8: "ans", 9: "ans", 10: "ans",
  11: "skip", 12: "ans", 13: "ans",
};

function Palette() {
  return (
    <g transform="translate(318 96)">
      <text x="0" y="0" fontSize="10.5" fill={MUTED} fontWeight="600" letterSpacing="0.04em">QUESTIONS</text>
      {Array.from({ length: 20 }, (_, i) => {
        const n = i + 1;
        const x = (i % 4) * 22;
        const y = 10 + Math.floor(i / 4) * 22;
        const st = STATE[n];
        const fill = st === "ans" ? ACCENT : st === "mark" ? "#6b5bd2" : st === "skip" ? "#fbeae3" : "#f1f3ef";
        const text = st === "ans" || st === "mark" ? "#ffffff" : st === "skip" ? "#b23c12" : MUTED;
        return (
          <g key={n}>
            <rect x={x} y={y} width="18" height="18" rx="4.5" fill={fill}
                  stroke={n === 14 ? INK : "none"} strokeWidth={n === 14 ? 1.4 : 0} />
            <text x={x + 9} y={y + 12.4} fontSize="8.5" textAnchor="middle" fill={n === 14 ? INK : text}
                  fontWeight="600">{n}</text>
          </g>
        );
      })}
    </g>
  );
}

const OPTIONS: [string, string][] = [["A", "2.40"], ["B", "3.33"], ["C", "4.80"], ["D", "12.0"]];
const BARS: [string, number][] = [["Farm power", 0.82], ["Soil & water", 0.68], ["Processing", 0.54]];

export default function HeroArt() {
  return (
    <svg className="hero-art" viewBox="0 0 490 384" role="presentation" aria-hidden="true" focusable="false"
         style={{ fontFamily: "system-ui, -apple-system, 'Segoe UI', sans-serif" }}>
      <defs>
        <filter id="ha-shadow" x="-15%" y="-15%" width="130%" height="140%">
          <feDropShadow dx="0" dy="8" stdDeviation="10" floodColor="#1d2a1f" floodOpacity="0.10" />
        </filter>
        <filter id="ha-shadow-2" x="-40%" y="-40%" width="180%" height="190%">
          <feDropShadow dx="0" dy="10" stdDeviation="12" floodColor="#1d2a1f" floodOpacity="0.16" />
        </filter>
      </defs>

      {/* test window */}
      <g filter="url(#ha-shadow)">
        <rect x="20.5" y="16.5" width="406" height="290" rx="14" fill="#ffffff" stroke={LINE} />
      </g>
      <text x="40" y="44" fontSize="12.5" fontWeight="650" fill={INK}>GATE AG · Full-length mock test 3</text>
      <g transform="translate(330 29)">
        <rect width="78" height="22" rx="6" fill={SOFT} />
        <circle cx="13" cy="11" r="5" fill="none" stroke={ACCENT} strokeWidth="1.4" />
        <path d="M13 8.4V11l1.7 1.1" stroke={ACCENT} strokeWidth="1.4" fill="none" strokeLinecap="round" />
        <text x="23" y="15" fontSize="11" fontWeight="650" fill={ACCENT} style={{ fontVariantNumeric: "tabular-nums" }}>01:42:18</text>
      </g>
      <line x1="21" y1="62.5" x2="426" y2="62.5" stroke={LINE} />
      <line x1="302.5" y1="63" x2="302.5" y2="306" stroke={LINE} />

      {/* question */}
      <text x="40" y="88" fontSize="10.5" fill={MUTED} fontWeight="600" letterSpacing="0.04em">QUESTION 14 · 1 MARK</text>
      <text x="40" y="110" fontSize="12.5" fill={INK}>A plough needs a draft of 2.4 kN at</text>
      <text x="40" y="128" fontSize="12.5" fill={INK}>5 km/h. The drawbar power (kW) is</text>
      {OPTIONS.map(([letter, value], i) => {
        const y = 140 + i * 33;
        const on = letter === "B";
        return (
          <g key={letter}>
            <rect x="40.5" y={y + 0.5} width="244" height="26" rx="7" fill={on ? SOFT : "#ffffff"}
                  stroke={on ? ACCENT : LINE} strokeWidth={on ? 1.4 : 1} />
            <circle cx="57" cy={y + 13.5} r="5.5" fill="#ffffff" stroke={on ? ACCENT : "#b9c2b6"} strokeWidth="1.4" />
            {on && <circle cx="57" cy={y + 13.5} r="2.8" fill={ACCENT} />}
            <text x="71" y={y + 17.5} fontSize="11.5" fill={on ? ACCENT : INK} fontWeight={on ? 650 : 400}>{letter}.  {value}</text>
          </g>
        );
      })}
      <g transform="translate(40 274)">
        <rect x="0.5" y="0.5" width="104" height="22" rx="6" fill="#ffffff" stroke={LINE} />
        <text x="52.5" y="15.5" fontSize="10.5" textAnchor="middle" fill={INK} fontWeight="600">Mark for review</text>
        <rect x="114" y="0" width="92" height="23" rx="6" fill={ACCENT} />
        <text x="160" y="15.5" fontSize="10.5" textAnchor="middle" fill="#ffffff" fontWeight="650">Save &amp; next</text>
      </g>

      <Palette />

      {/* result card */}
      <g transform="translate(298 222)" filter="url(#ha-shadow-2)">
        <rect x="0.5" y="0.5" width="164" height="118" rx="12" fill="#ffffff" stroke={LINE} />
      </g>
      <g transform="translate(298 222)">
        <text x="16" y="24" fontSize="10.5" fill={MUTED} fontWeight="600" letterSpacing="0.04em">YOUR SCORE</text>
        <text x="16" y="52" fontSize="24" fontWeight="750" fill={INK} style={{ fontVariantNumeric: "tabular-nums" }}>71.5</text>
        <text x="72" y="52" fontSize="11.5" fill={MUTED}>/ 100 · rank 12</text>
        {BARS.map(([label, v], i) => (
          <g key={label} transform={`translate(16 ${66 + i * 16})`}>
            <text x="0" y="8" fontSize="9.5" fill={MUTED}>{label}</text>
            <rect x="66" y="2" width="68" height="6" rx="3" fill="#eef0ec" />
            <rect x="66" y="2" width={68 * v} height="6" rx="3" fill={ACCENT} opacity={1 - i * 0.22} />
          </g>
        ))}
      </g>
    </svg>
  );
}
