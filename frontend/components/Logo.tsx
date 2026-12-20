/** The site's mark, drawn to match the app icon (a leaf over two furrows). Decorative: the name is next to it. */
export default function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect width="32" height="32" rx="8" fill="#2f6b3a" />
      <path d="M16 5.2c4.6 3 6.6 6.6 6.6 10.2a6.6 6.6 0 0 1-13.2 0c0-3.6 2-7.2 6.6-10.2z" fill="#ffffff" />
      <g stroke="#2f6b3a" strokeLinecap="round" fill="none">
        <path d="M16 8.6V23" strokeWidth="1.7" />
        <path d="m16 12.6-2.9-2M16 12.6l2.9-2M16 16.8l-3.4-2.4M16 16.8l3.4-2.4" strokeWidth="1.3" />
      </g>
      <g stroke="#f6c445" strokeLinecap="round" fill="none">
        <path d="M6.5 25.2q9.5-3.4 19 0" strokeWidth="2" />
        <path d="M10 28.2q6-2 12 0" strokeWidth="1.6" />
      </g>
    </svg>
  );
}
