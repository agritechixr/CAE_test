import type { Metadata } from "next";
import { notFound } from "next/navigation";
import MagazineCards from "@/components/MagazineCards";
import NewsIssue from "@/components/NewsIssue";
import { isKind, issueDate, issuePath, KIND_NAME, loadIssue, loadIssues } from "@/lib/magazine";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";
type Props = { params: Promise<{ kind: string; first?: string[] }> };

/** /current-affairs/weekly is always the newest issue; /current-affairs/weekly/2026-12-21 is that one. */
async function load({ params }: Props) {
  const { kind, first = [] } = await params;
  return isKind(kind) && first.length < 2 ? loadIssue(kind, first[0]) : null;
}

export async function generateMetadata(props: Props): Promise<Metadata> {
  const i = await load(props);
  if (!i) return { title: "Agriculture current affairs" };
  const date = issueDate(i.kind, i);
  return {
    title: `Agriculture current affairs, ${date}`,
    description: `${KIND_NAME[i.kind]} for ${date}: ${i.count} agriculture news items with their sources, for ICAR, BPSC, UPPSC, RPSC and other exams.`,
    alternates: { canonical: `${SITE_URL}${issuePath(i.kind, i)}` },
  };
}

export default async function IssuePage(props: Props) {
  const issue = await load(props);
  if (issue) return <NewsIssue issue={issue} />;
  const { kind, first } = await props.params;
  if (!isKind(kind) || first) notFound();
  return (
    <>
      <h1>{KIND_NAME[kind]}</h1>
      <p className="muted">The first issue is not out yet. You can read these now:</p>
      <MagazineCards issues={await loadIssues()} />
    </>
  );
}
