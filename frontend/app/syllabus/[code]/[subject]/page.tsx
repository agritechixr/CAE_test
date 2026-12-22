import { permanentRedirect } from "next/navigation";
import { legacyTarget } from "@/lib/paperflow";

export const dynamic = "force-dynamic";

/** Old address: the exam's pages now live under /exams/CODE (see lib/paperflow.ts). */
export default async function Old({ params, searchParams }: { params: Promise<{ code: string; subject: string }>; searchParams: Promise<{ g?: string }> }) {
  const p = await params;
  const { g } = await searchParams;
  permanentRedirect(await legacyTarget(p.code, { g, subject: p.subject, section: "syllabus" }));
}
