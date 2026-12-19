import type { Metadata } from "next";
import Link from "next/link";
import OneOpen from "@/components/OneOpen";
import SiteFooter from "@/components/SiteFooter";
import SiteHeader from "@/components/SiteHeader";
import Tracker from "@/components/Tracker";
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
        <SiteHeader />
        <main>{children}</main>
        <SiteFooter />
        <OneOpen />
        <Tracker />
      </body>
    </html>
  );
}
