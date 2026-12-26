import { notFound, permanentRedirect } from "next/navigation";
import { loadFlow, onlyPaper, sectionExamPath, sectionPaperPath } from "@/lib/paperflow";

/** A paper's old combined page (Syllabus / Tests) opens its tests; a paper set per functional group opens the exam's
 *  Mock tests tab, where the groups are listed. */
export default async function PaperPage({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const flow = await loadFlow(code);
  if (flow.choices.some((c) => c.key === key && c.papers.length > 1)) permanentRedirect(sectionExamPath(flow.exam.code, "tests"));
  const paper = flow.papers.find((p) => p.key === key);
  if (!paper) notFound();
  permanentRedirect(onlyPaper(flow) ? sectionExamPath(flow.exam.code, "tests") : sectionPaperPath(flow.exam.code, paper.key, "tests"));
}
