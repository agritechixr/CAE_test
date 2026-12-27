import type { Metadata } from "next";
import { loadExam } from "@/lib/examinfo";
import { KindPage } from "@/lib/sectionpage";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  return { title: `${data.exam.short_name} full mock tests`, description: `${data.exam.name}: full-length mock tests, paper by paper, in the real pattern and time, with rank and percentile.` };
}

export default async function Page({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  return <KindPage code={(await params).code} g={(await searchParams).g} kind="full" />;
}
