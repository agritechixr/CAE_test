import type { Metadata } from "next";
import { KINDS, byPaper, loadFlow, shortPaper } from "@/lib/paperflow";
import { KindPage } from "@/lib/sectionpage";

export const dynamic = "force-dynamic";

type Props = { params: Promise<{ code: string; group: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { code, group } = await params;
  const flow = await loadFlow(code);
  const paper = byPaper(flow, flow.tests.filter(KINDS.pyq.pick)).find((g) => g.key === group);
  return { title: `${flow.exam.short_name} ${paper ? shortPaper(paper.name) : ""} previous-year papers` };
}

/** One paper's previous-year papers. */
export default async function Page({ params }: Props) {
  const { code, group } = await params;
  return <KindPage code={code} kind="pyq" group={group} />;
}
