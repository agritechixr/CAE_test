import type { Metadata, Viewport } from "next";
import { cookies } from "next/headers";
import FirstVisit from "@/components/FirstVisit";
import InstallApp from "@/components/InstallApp";
import OneOpen from "@/components/OneOpen";
import OfferStrip from "@/components/OfferStrip";
import { ResumePrompt } from "@/components/UnfinishedTests";
import { api } from "@/lib/api";
import FooterGate from "@/components/FooterGate";
import { FreeOfferProvider } from "@/lib/freeoffer";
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
  title: { default: "Agricultural Engineering Tests · Mock tests for GATE AG, ICAR, BPSC, UPPSC, RPSC", template: `%s · ${SITE_NAME}` },
  description: DESCRIPTION,
  applicationName: SITE_NAME,
  keywords: ["agricultural engineering mock test", "GATE AG mock test", "GATE agricultural engineering", "ICAR PG agricultural engineering",
    "BPSC assistant engineer agriculture", "UPPSC AE agriculture", "RPSC AAE", "CWC assistant manager technical",
    "ICAR technical assistant T-3 agricultural engineering", "ASRB T-3 workshop staff",
    "agricultural engineering previous year papers"],
  openGraph: { type: "website", siteName: SITE_NAME, locale: "en_IN", title: "Agricultural Engineering Mock Tests", description: DESCRIPTION, url: SITE_URL },
  twitter: { card: "summary", title: "Agricultural Engineering Mock Tests", description: DESCRIPTION },
  appleWebApp: { capable: true, title: "AgriEngg Tests", statusBarStyle: "default" },
  // "./" is the address of the page itself. A fixed address here would tell Google that every page is a copy of the home page.
  alternates: { canonical: "./" },
};

export const viewport: Viewport = { themeColor: "#2f6b3a" };

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // The launch offer strip shows only while places are left; a slow or failed answer just hides it.
  // While the first students get everything free, the strip says that instead.
  const [offer, early] = await Promise.all([api.offer().catch(() => null), api.earlyOffer().catch(() => null)]);
  const packs = offer?.left && !early?.left ? await api.packs().catch(() => []) : [];
  const prices = packs.flatMap((p) => (!p.is_free && p.offer_price_paise != null ? [p.offer_price_paise] : []));
  const strip = early && early.left > 0 ? { price: "₹0", left: early.left, total: early.total, free: true }
    : offer && offer.left && offer.total && prices.length
      ? { price: `₹${(Math.min(...prices) / 100).toLocaleString("en-IN")}`, left: offer.left, total: offer.total } : null;
  const signedIn = (await cookies()).has("session"); // no "sign up free" for someone who has
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Apply the collapsed sidebar and hide the closed "New here?" note before the first paint, so nothing jumps. */}
        <script dangerouslySetInnerHTML={{ __html: "try{if(localStorage.getItem('sidebar-collapsed')==='1')document.documentElement.classList.add('sidebar-collapsed');if(localStorage.getItem('agri:welcomed')==='1')document.documentElement.classList.add('welcomed')}catch(e){}" }} />
      </head>
      <body>
        {strip && <OfferStrip {...strip} signedIn={signedIn} />}
        <SiteHeader />
        <main><FreeOfferProvider value={early && early.left > 0 ? early : null}><FirstVisit />{children}</FreeOfferProvider></main>
        <FooterGate><SiteFooter /></FooterGate>
        <OneOpen />
        <Tracker />
        <InstallApp />
        <ResumePrompt signedIn={signedIn} />
      </body>
    </html>
  );
}
