import type { Metadata } from "next";
import { loadExam } from "@/lib/examinfo";
import { KindPage } from "@/lib/sectionpage";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  return { title: `${data.exam.short_name} previous-year papers`, description: `${data.exam.name}: previous-year question papers with solutions.` };
}

export default async function Page({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  return <KindPage code={(await params).code} g={(await searchParams).g} kind="pyq" />;
}
