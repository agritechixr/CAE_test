import { permanentRedirect } from "next/navigation";

export const dynamic = "force-dynamic";

/** Old address: exams and their tests are chosen on /exams. */
export default async function Old({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const { exam } = await searchParams;
  permanentRedirect(exam ? `/exams/${encodeURIComponent(exam)}` : "/exams");
}
