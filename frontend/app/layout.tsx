import type { Metadata } from "next";
import Link from "next/link";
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
            <Link href="/exams">Examinations</Link>
          </nav>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
