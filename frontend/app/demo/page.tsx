import type { Metadata } from "next";
import BackToTop from "@/components/BackToTop";
import DemoBrowser from "@/components/DemoBrowser";
import { api, type PublicPack, type PublicTest } from "@/lib/api";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Free demo tests · AgriEngg Mock Tests" };

export default async function DemoPage() {
  let exams: { code: string; short_name: string }[] = [];
  let tests: PublicTest[] = [];
  let packs: PublicPack[] = [];
  let failed = false;
  try {
    const [categories, all, allPacks] = await Promise.all([api.categories(), api.tests(), api.packs()]);
    tests = all;
    packs = allPacks;
    exams = categories.flatMap((c) => c.examinations.map((e) => ({ code: e.code, short_name: e.short_name })));
  } catch {
    failed = true;
  }

  return (
    <>
      <section className="hero">
        <h1>🎁 Free demo tests</h1>
        <p className="lead">
          Try every test before you pay. Each previous-year paper and full-length mock has a free <b>20-question demo</b>,
          and each topic test a free <b>10-question demo</b>, with score, answers and solutions.
        </p>
        <ol className="flow">
          <li><span>1</span>Try a free demo</li>
          <li><span>2</span>See your score and solutions</li>
          <li><span>3</span>Unlock every full test of your exam with one pack</li>
        </ol>
      </section>
      {failed ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <DemoBrowser exams={exams} tests={tests} packs={packs} />
      )}
      <BackToTop />
    </>
  );
}
