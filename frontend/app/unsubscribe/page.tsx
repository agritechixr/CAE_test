import type { Metadata } from "next";
import WeeklyEmailChoice from "@/components/WeeklyEmailChoice";

export const metadata: Metadata = { title: "Weekly email", robots: { index: false, follow: false } };

/** The link at the bottom of every weekly email: turn the email off (or on again), no login needed. */
export default async function UnsubscribePage({ searchParams }: { searchParams: Promise<{ u?: string; t?: string }> }) {
  const { u = "", t = "" } = await searchParams;
  return <WeeklyEmailChoice u={u} t={t} />;
}
