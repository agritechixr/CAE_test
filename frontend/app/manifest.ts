import type { MetadataRoute } from "next";

/** Lets students install the site as an app on their phone (home-screen icon, full-screen window). */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "AgriEngg Mock Tests",
    short_name: "AgriEngg Tests",
    description: "Mock tests for GATE AG, ICAR PG, BPSC, UPPSC, RPSC and CWC Agricultural Engineering exams.",
    start_url: "/?source=app",
    scope: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#ffffff",
    theme_color: "#2f6b3a",
    lang: "en-IN",
    categories: ["education"],
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icons/maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
