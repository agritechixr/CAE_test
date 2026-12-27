import type { Metadata } from "next";
import { loadExam } from "@/lib/examinfo";
import { KindPage } from "@/lib/sectionpage";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  return { title: `${data.exam.short_name} chapter-wise tests`, description: `${data.exam.name}: chapter-wise tests for every paper, 30 questions each, with solutions.` };
}

export default async function Page({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  return <KindPage code={(await params).code} g={(await searchParams).g} kind="chapter" />;
}
