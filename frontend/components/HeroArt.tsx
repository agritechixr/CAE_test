/** Home page illustration (original artwork, inline SVG so it loads instantly and stays sharp): a tractor in a
 *  green field under the sun, a sprinkler watering the crops, and an answer sheet with ticks and a score chart,
 *  for "Agricultural Engineering + exam practice". Decorative: hidden from screen readers. */
export default function HeroArt() {
  return (
    <svg className="hero-art" viewBox="0 0 480 360" role="presentation" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="ha-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#dcf0f6" />
          <stop offset="1" stopColor="#f4fbf2" />
        </linearGradient>
        <linearGradient id="ha-field" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#7fbf6a" />
          <stop offset="1" stopColor="#4e9a4a" />
        </linearGradient>
        <filter id="ha-shadow" x="-20%" y="-20%" width="140%" height="150%">
          <feDropShadow dx="0" dy="6" stdDeviation="7" floodColor="#1d2a1f" floodOpacity="0.16" />
        </filter>
        <clipPath id="ha-frame"><rect x="8" y="8" width="464" height="344" rx="28" /></clipPath>
      </defs>

      <g clipPath="url(#ha-frame)">
        <rect x="8" y="8" width="464" height="344" fill="url(#ha-sky)" />

        {/* sun */}
        <g transform="translate(392 70)">
          <g className="ha-sun">{/* spins around its own centre; the outer group places it */}
            {Array.from({ length: 12 }, (_, i) => (
              <rect key={i} x="-3" y="-52" width="6" height="14" rx="3" fill="#f6c445" opacity="0.75"
                    transform={`rotate(${i * 30})`} />
            ))}
          </g>
          <circle r="30" fill="#f6c445" />
          <circle r="30" fill="none" stroke="#f0a92e" strokeWidth="3" opacity="0.5" />
        </g>

        {/* clouds */}
        <g fill="#ffffff" opacity="0.9">
          <ellipse cx="96" cy="64" rx="34" ry="13" />
          <ellipse cx="120" cy="56" rx="22" ry="14" />
          <ellipse cx="270" cy="42" rx="26" ry="10" />
        </g>

        {/* hills and field */}
        <path d="M8 214 C 90 176 170 186 250 206 S 400 188 472 200 V352 H8 Z" fill="#a9d68f" />
        <path d="M8 246 C 120 220 230 232 330 246 S 440 238 472 242 V352 H8 Z" fill="url(#ha-field)" />
        {/* crop rows */}
        <g stroke="#3d8a3e" strokeWidth="3" strokeLinecap="round" fill="none" opacity="0.55">
          <path d="M20 300 C 120 270 240 268 470 286" />
          <path d="M20 324 C 130 294 250 292 470 310" />
          <path d="M20 348 C 140 318 260 316 470 334" />
        </g>
        <g fill="#2f7a35">
          {[40, 78, 116, 154, 192].map((x, i) => (
            <g key={x} transform={`translate(${x} ${292 - i * 3})`}>
              <path d="M0 0 C -6 -10 -2 -18 0 -20 C 2 -18 6 -10 0 0 Z" />
              <path d="M0 -4 C -10 -8 -12 -14 -12 -16 C -6 -14 -2 -10 0 -4 Z" opacity="0.8" />
              <path d="M0 -4 C 10 -8 12 -14 12 -16 C 6 -14 2 -10 0 -4 Z" opacity="0.8" />
            </g>
          ))}
        </g>

        {/* sprinkler with water drops */}
        <g transform="translate(222 262)">
          <rect x="-3" y="-34" width="6" height="34" rx="2" fill="#6b7d70" />
          <circle cy="-36" r="6" fill="#4a90c8" />
          <g className="ha-drops" fill="#4a90c8">
            <circle cx="-26" cy="-52" r="3.5" /><circle cx="-44" cy="-40" r="3" /><circle cx="-56" cy="-22" r="2.5" />
            <circle cx="26" cy="-52" r="3.5" /><circle cx="44" cy="-40" r="3" /><circle cx="56" cy="-22" r="2.5" />
            <circle cx="0" cy="-60" r="3" />
          </g>
          <path d="M-58 -18 C -40 -66 40 -66 58 -18" fill="none" stroke="#4a90c8" strokeWidth="2"
                strokeDasharray="3 6" opacity="0.6" />
        </g>

        {/* tractor */}
        <g className="ha-tractor" transform="translate(54 196)">
          <rect x="10" y="40" width="96" height="34" rx="8" fill="#d9483b" />
          <rect x="58" y="8" width="44" height="40" rx="6" fill="#d9483b" />
          <rect x="65" y="14" width="30" height="22" rx="4" fill="#cfe9f5" />
          <rect x="16" y="30" width="8" height="16" rx="2" fill="#4a4a4a" />
          <rect x="100" y="52" width="16" height="8" rx="3" fill="#b8392e" />
          {/* rear wheel */}
          <circle cx="82" cy="78" r="26" fill="#2b2b2b" />
          <circle cx="82" cy="78" r="13" fill="#f6c445" />
          <circle cx="82" cy="78" r="4" fill="#2b2b2b" />
          {/* front wheel */}
          <circle cx="28" cy="86" r="16" fill="#2b2b2b" />
          <circle cx="28" cy="86" r="8" fill="#f6c445" />
          <circle cx="28" cy="86" r="3" fill="#2b2b2b" />
        </g>

        {/* answer sheet */}
        <g filter="url(#ha-shadow)" transform="translate(262 108)">
          <rect width="168" height="132" rx="14" fill="#ffffff" />
          <rect width="168" height="30" rx="14" fill="#2f6b3a" />
          <rect y="16" width="168" height="14" fill="#2f6b3a" />
          <rect x="14" y="10" width="64" height="10" rx="5" fill="#ffffff" opacity="0.9" />
          <circle cx="146" cy="15" r="7" fill="#f6c445" />
          {[0, 1, 2].map((row) => (
            <g key={row} transform={`translate(14 ${44 + row * 27})`}>
              <circle cx="8" cy="8" r="8" fill={row === 2 ? "#e9eee8" : "#dff2da"} />
              {row < 2 ? (
                <path d="M4 8.5 L7 11.5 L12.5 5" fill="none" stroke="#2f8a3c" strokeWidth="2.4"
                      strokeLinecap="round" strokeLinejoin="round" />
              ) : (
                <circle cx="8" cy="8" r="2.5" fill="#9aa89c" />
              )}
              {[0, 1, 2, 3].map((b) => (
                <circle key={b} cx={34 + b * 22} cy="8" r="6.5"
                        fill={(row === 0 && b === 1) || (row === 1 && b === 3) ? "#2f6b3a" : "#ffffff"}
                        stroke="#b9c6bb" strokeWidth="1.6" />
              ))}
              <rect x="122" y="4" width="18" height="8" rx="4" fill="#e9eee8" />
            </g>
          ))}
        </g>

        {/* score card */}
        <g filter="url(#ha-shadow)" transform="translate(352 228)">
          <rect width="104" height="84" rx="12" fill="#ffffff" />
          <rect x="12" y="12" width="44" height="8" rx="4" fill="#cfd8d0" />
          {[22, 34, 28, 44].map((h, i) => (
            <rect key={i} x={14 + i * 20} y={70 - h} width="12" height={h} rx="3"
                  fill={i === 3 ? "#2f6b3a" : "#9fd18c"} />
          ))}
          <path d="M18 50 L38 40 L58 44 L82 28" fill="none" stroke="#f0a92e" strokeWidth="2.5"
                strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="82" cy="28" r="3.5" fill="#f0a92e" />
        </g>
      </g>
    </svg>
  );
}
