/** Original illustration for the pack offer: a discount ticket over a stack of papers, a stopwatch and a trophy. */
export default function OfferArt({ percent }: { percent: number | null }) {
  return (
    <svg className="offer-art" viewBox="0 0 320 240" role="img" aria-hidden="true">
      <defs>
        <linearGradient id="of-ticket" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#ff9f43" />
          <stop offset="1" stopColor="#e2572b" />
        </linearGradient>
        <linearGradient id="of-cup" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffd86b" />
          <stop offset="1" stopColor="#f0a92e" />
        </linearGradient>
      </defs>
      {/* confetti */}
      <g className="of-confetti">
        <rect x="30" y="28" width="8" height="8" rx="2" fill="#f6c445" transform="rotate(20 34 32)" />
        <rect x="282" y="40" width="8" height="8" rx="2" fill="#3d7fb8" transform="rotate(-15 286 44)" />
        <circle cx="262" cy="18" r="4" fill="#e2572b" />
        <circle cx="58" cy="200" r="4" fill="#2f6b3a" />
        <rect x="292" y="180" width="7" height="7" rx="2" fill="#8a5cb8" transform="rotate(30 295 183)" />
        <circle cx="18" cy="120" r="3" fill="#3d7fb8" />
      </g>
      {/* stack of papers */}
      <g transform="translate(60 70)">
        <rect x="10" y="18" width="130" height="150" rx="10" fill="#dfe9dc" transform="rotate(-8 75 93)" />
        <rect x="6" y="10" width="130" height="150" rx="10" fill="#eef4ec" transform="rotate(-3 71 85)" />
        <rect x="0" y="0" width="130" height="150" rx="10" fill="#fff" stroke="#d3ddd0" />
        <rect x="14" y="16" width="70" height="9" rx="4" fill="#2f6b3a" />
        {[40, 62, 84, 106, 128].map((y, i) => (
          <g key={y}>
            <circle cx="22" cy={y} r="6" fill={i < 3 ? "#2f6b3a" : "none"} stroke="#2f6b3a" strokeWidth="2" />
            {i < 3 && <path d={`M19 ${y} l2.5 2.5 l4.5 -5`} stroke="#fff" strokeWidth="2" fill="none" strokeLinecap="round" />}
            <rect x="36" y={y - 4} width={i % 2 ? 60 : 80} height="8" rx="4" fill="#e3e9e1" />
          </g>
        ))}
      </g>
      {/* stopwatch */}
      <g transform="translate(46 56)">
        <circle r="26" fill="#fff" stroke="#3d7fb8" strokeWidth="5" />
        <rect x="-6" y="-38" width="12" height="9" rx="3" fill="#3d7fb8" />
        <path d="M0 0 L0 -15" stroke="#1f3a25" strokeWidth="3" strokeLinecap="round" className="of-hand" />
        <path d="M0 0 L10 6" stroke="#1f3a25" strokeWidth="3" strokeLinecap="round" />
        <circle r="3" fill="#1f3a25" />
      </g>
      {/* trophy */}
      <g transform="translate(250 150)">
        <path d="M-22 -30 h44 v18 a22 22 0 0 1 -44 0 z" fill="url(#of-cup)" />
        <path d="M-22 -24 h-10 a10 10 0 0 0 10 16 M22 -24 h10 a10 10 0 0 1 -10 16" stroke="#f0a92e" strokeWidth="4" fill="none" />
        <rect x="-5" y="8" width="10" height="12" fill="#f0a92e" />
        <rect x="-16" y="20" width="32" height="9" rx="3" fill="#2f6b3a" />
        <path d="M0 -24 l3 6 l6 1 l-4.5 4 l1 6 l-5.5 -3 l-5.5 3 l1 -6 l-4.5 -4 l6 -1 z" fill="#fff" opacity="0.9" />
      </g>
      {/* discount ticket */}
      <g transform="translate(206 66) rotate(-10)">
      <g className="of-ticket">
        <path d="M-62 -34 h124 v22 a12 12 0 0 0 0 24 v22 h-124 v-22 a12 12 0 0 0 0 -24 z" fill="url(#of-ticket)" />
        <path d="M-30 -30 v60" stroke="#fff" strokeWidth="2" strokeDasharray="4 4" opacity="0.7" />
        <text x="16" y="6" textAnchor="middle" fill="#fff" fontSize={percent ? 30 : 22} fontWeight="800"
              fontFamily="system-ui, sans-serif">{percent ? `${percent}%` : "1 YEAR"}</text>
        <text x="16" y="24" textAnchor="middle" fill="#fff" fontSize="11" fontWeight="700" letterSpacing="2"
              fontFamily="system-ui, sans-serif">{percent ? "OFF" : "ALL-IN-ONE"}</text>
        <text x="-46" y="5" textAnchor="middle" fill="#fff" fontSize="16" fontFamily="system-ui, sans-serif">★</text>
      </g>
      </g>
    </svg>
  );
}
