const dev = process.env.NODE_ENV !== "production";

// Content Security Policy: only this site's own scripts plus Razorpay Checkout and the "Continue with Google" button.
// 'unsafe-inline' is needed for Next.js's inline boot scripts and KaTeX styles.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline' https://checkout.razorpay.com https://accounts.google.com/gsi/client${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style",
  "img-src 'self' data: blob: https:",
  "font-src 'self' data:",
  "connect-src 'self' https://*.razorpay.com https://accounts.google.com/gsi/",
  "frame-src https://api.razorpay.com https://checkout.razorpay.com https://accounts.google.com/gsi/",
  "frame-ancestors 'none'",
  "form-action 'self' https://api.razorpay.com",
  "base-uri 'self'",
  "object-src 'none'",
].join("; ");

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  // A second build for checks (NEXT_DIST_DIR=.next-check) leaves the live site's .next alone.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  poweredByHeader: false,
  // The two ICAR T-3/T-4 pages were merged into one exam covering every functional group.
  async redirects() {
    // Short addresses people type by hand: every exam's tests start from the Exams page.
    const typed = ["/tests", "/test", "/mock", "/mocks"].map((source) => ({ source, destination: "/mock-tests", permanent: false }));
    return typed.concat(["ICAR_TA_AE", "ICAR_TA_AGRI"].flatMap((old) => [
      { source: `/:section(exams|syllabus|guides|mock-tests|papers)/${old}`, destination: "/:section/ICAR_T3_T4", permanent: true },
      { source: `/:section(exams|syllabus|guides|mock-tests|papers)/${old}/:rest*`, destination: "/:section/ICAR_T3_T4/:rest*", permanent: true },
    ]));
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
