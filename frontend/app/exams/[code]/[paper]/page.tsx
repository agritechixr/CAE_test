import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { ContinueChip } from "@/components/LastVisit";
import { FlowHead, GroupTiles, PaperHub } from "@/components/PaperPages";
import { examPath, loadFlow, onlyPaper, testsOf } from "@/lib/paperflow";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const flow = await loadFlow(code);
  const p = flow.papers.find((x) => x.key === paper);
  const c = flow.choices.find((x) => x.key === paper);
  const name = p ? (p.head ? `${p.head.name} ${p.name}` : p.name) : c?.name ?? "";
  return { title: `${flow.exam.short_name} ${name}: syllabus and tests` };
}

/** A paper's home (Syllabus / Tests), or for a paper set per functional group, the groups to choose from. */
export default async function PaperPage({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const flow = await loadFlow(code);
  const choice = flow.choices.find((c) => c.key === key && c.papers.length > 1);
  if (choice) {
    return (
      <>
        <FlowHead flow={flow} extra={[{ label: choice.name }]} />
        <ContinueChip code={flow.exam.code} />
        <div className="tiles-head"><h2>{choice.name}: choose your functional group</h2></div>
        <p className="muted">This paper is set separately for each group. You apply for one group, so pick yours.</p>
        <GroupTiles flow={flow} choice={choice} />
      </>
    );
  }
  const paper = flow.papers.find((p) => p.key === key);
  if (!paper) notFound();
  if (onlyPaper(flow)) permanentRedirect(examPath(flow.exam.code));
  return (
    <>
      <FlowHead flow={flow} paper={paper} />
      <PaperHub flow={flow} paper={paper} tests={testsOf(paper, flow)} />
    </>
  );
}
