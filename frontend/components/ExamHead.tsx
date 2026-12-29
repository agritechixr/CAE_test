import Link from "next/link";
import ExamArt from "@/components/ExamArt";
import { Crumbs } from "@/components/ExamNav";
import type { ExamInfo } from "@/lib/examinfo";
import { examNote } from "@/lib/examnotes";

/** The top of an exam's own pages: the trail back up, and the exam's drawing and name. */
export default function ExamHead({ exam, backLabel, back, crumbs }: {
  exam: Pick<ExamInfo, "code" | "short_name" | "name">; backLabel: string; back?: string;
  crumbs?: { label: string; href?: string }[]; // on a page below the exam's section page: the trail back up
}) {
  return (
    <>
      {crumbs
        ? <Crumbs items={[{ label: backLabel, href: back ?? "/exams" }, ...crumbs]} />
        : <p className="breadcrumb"><Link href={back ?? "/exams"}>← {backLabel}</Link></p>}
      <div className={`exam-hero${crumbs ? " compact" : ""}`}>
        <ExamArt code={exam.code} label="" wide />
        <div className="exam-hero-text">
          <h1>{exam.short_name}</h1>
          <p>{exam.name}</p>
        </div>
      </div>
      {examNote(exam.code) && <p className="notice">{examNote(exam.code)}</p>}
    </>
  );
}
