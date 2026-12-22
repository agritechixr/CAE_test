import type { Metadata } from "next";
import { MockList } from "@/components/ExamTestPages";
import { Progress } from "@/components/LastVisit";
import { FlowHead } from "@/components/PaperPages";
import { loadPaper, paperPath } from "@/lib/paperflow";
import { natural } from "@/lib/testnames";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const { flow } = await loadPaper(code, paper);
  return { title: `${flow.exam.short_name} full-length mock tests` };
}

export default async function FullMocks({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const full = tests.filter((t) => t.kind === "full_length").sort(natural);
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Tests", href: `${paperPath(flow.exam.code, paper.key)}/tests` }, { label: "Full-length mock tests" }]} />
      <div className="tiles-head"><h2>Full-length mock tests</h2><span className="muted small">{full.length}</span></div>
      <Progress slugs={full.map((t) => t.slug)} />
      {full.length ? <MockList tests={full} names={[flow.exam.name, flow.exam.short_name]} /> : <p className="muted">None yet for this paper.</p>}
    </>
  );
}
