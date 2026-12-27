import { redirect } from "next/navigation";
import { kindGroups, kindPath, loadPaper } from "@/lib/paperflow";

export const dynamic = "force-dynamic";

/** Earlier address: a paper's tests of this kind are now under the exam's Mock tests page. */
export default async function Moved({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper } = await loadPaper(code, key);
  const groups = kindGroups(flow, "full");
  const own = groups.length > 1 ? groups.find((g) => g.key === paper.key) : undefined;
  redirect(kindPath(flow.exam.code, "full", own?.key));
}
