import Link from "next/link";
import ExamArt from "@/components/ExamArt";
import { Crumbs } from "@/components/ExamNav";
import type { ExamInfo } from "@/lib/examinfo";

// An exam's three sections, each its own page: syllabus, mock tests and the preparation guide.
const TABS = [
  { key: "syllabus", label: "Syllabus", href: (c: string) => `/syllabus/${c}` },
  { key: "tests", label: "Mock tests", href: (c: string) => `/mock-tests/${c}` },
  { key: "guides", label: "Preparation guide", href: (c: string) => `/guides/${c}` },
] as const;

export type ExamSection = (typeof TABS)[number]["key"];

/** The top of an exam's own pages: back link, the exam's drawing and name, and tabs to its other sections. */
export default function ExamHead({ exam, section, backLabel, back, crumbs }: {
  exam: Pick<ExamInfo, "code" | "short_name" | "name">; section: ExamSection; backLabel: string; back?: string;
  crumbs?: { label: string; href?: string }[]; // on a page below the exam's section page: the trail back up
}) {
  const tab = TABS.find((t) => t.key === section);
  const active = section;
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
      <nav className="exam-tabs" aria-label={`${exam.short_name} sections`}>
        {TABS.map((t) => (
          <Link key={t.key} href={t.href(exam.code)} className={t.key === active ? "active" : undefined}
                aria-current={t.key === active ? "page" : undefined}>{t.label}</Link>
        ))}
      </nav>
    </>
  );
}
