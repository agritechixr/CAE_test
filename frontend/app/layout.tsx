import type { Metadata } from "next";
import Link from "next/link";
import AuthNav from "@/components/AuthNav";
import SiteFooter from "@/components/SiteFooter";
import "katex/dist/katex.min.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agricultural Engineering Mock Tests",
  description: "Mock tests for GATE AG, ICAR PG, BPSC and state Agricultural Engineering examinations.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header>
          <nav>
            <Link href="/" className="brand">AgriEngg Mock Tests</Link>
            <Link href="/#syllabus">Syllabus &amp; PYQs</Link>
            <Link href="/#mock-tests">Mock tests</Link>
            <Link href="/series">Test series</Link>
            <AuthNav />
          </nav>
        </header>
        <main>{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
