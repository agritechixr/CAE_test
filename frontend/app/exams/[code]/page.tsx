import { permanentRedirect } from "next/navigation";

/** Syllabus and Mock tests are separate tabs now: an exam's old combined page opens its Mock tests tab. */
export default async function ExamPage({ params }: { params: Promise<{ code: string }> }) {
  permanentRedirect(`/mock-tests/${encodeURIComponent((await params).code)}`);
}
