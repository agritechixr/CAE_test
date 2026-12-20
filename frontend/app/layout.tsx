import type { Metadata, Viewport } from "next";
import Link from "next/link";
import InstallApp from "@/components/InstallApp";
import OneOpen from "@/components/OneOpen";
import SiteFooter from "@/components/SiteFooter";
import SiteHeader from "@/components/SiteHeader";
import Tracker from "@/components/Tracker";
import { SITE_NAME, SITE_URL } from "@/lib/site";
import "katex/dist/katex.min.css";
import "./globals.css";

const DESCRIPTION = "Online mock tests, previous-year papers and chapter tests for Agricultural Engineering exams: "
  + "GATE AG, ICAR PG (AIEEA), BPSC AE, UPPSC AE, RPSC AAE, CWC Assistant Manager and ICAR Technical Assistant (T-3/T-4). Answers with explanations, "
  + "rank and percentile.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "Agricultural Engineering Mock Tests · GATE AG, ICAR, BPSC, UPPSC, RPSC, CWC", template: `%s · ${SITE_NAME}` },
  description: DESCRIPTION,
  applicationName: SITE_NAME,
  keywords: ["agricultural engineering mock test", "GATE AG mock test", "GATE agricultural engineering", "ICAR PG agricultural engineering",
    "BPSC assistant engineer agriculture", "UPPSC AE agriculture", "RPSC AAE", "CWC assistant manager technical",
    "ICAR technical assistant T-3 agricultural engineering", "ASRB T-3 workshop staff",
    "agricultural engineering previous year papers"],
  openGraph: { type: "website", siteName: SITE_NAME, locale: "en_IN", title: "Agricultural Engineering Mock Tests", description: DESCRIPTION, url: SITE_URL },
  twitter: { card: "summary", title: "Agricultural Engineering Mock Tests", description: DESCRIPTION },
  appleWebApp: { capable: true, title: "AgriEngg Tests", statusBarStyle: "default" },
  alternates: { canonical: SITE_URL },
};

export const viewport: Viewport = { themeColor: "#2f6b3a" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SiteHeader />
        <main>{children}</main>
        <SiteFooter />
        <OneOpen />
        <Tracker />
        <InstallApp />
      </body>
    </html>
  );
}
