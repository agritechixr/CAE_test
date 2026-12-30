import type { Metadata } from "next";
import BackToTop from "@/components/BackToTop";
import DailyMockCard from "@/components/DailyMockCard";
import DemoBrowser from "@/components/DemoBrowser";
import Link from "next/link";
import { cookies } from "next/headers";
import { dailyMockNow } from "@/lib/free";
import { api, type PublicPack, type PublicTest } from "@/lib/api";
import Icon from "@/components/Icon";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Free Agricultural Engineering mock tests", description: "Free Agricultural Engineering mock tests and sample papers for GATE AG, ICAR PG, BPSC, UPPSC, RPSC and CWC: no payment needed." };

export default async function DemoPage() {
  let exams: { code: string; short_name: string }[] = [];
  let tests: PublicTest[] = [];
  let packs: PublicPack[] = [];
  let failed = false;
  const signedIn = (await cookies()).has("session");
  const [mock, early] = await Promise.all([dailyMockNow(), api.earlyOffer().catch(() => null)]);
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
        <h1><Icon name="gift" size={28} className="accent" /> Free tests</h1>
        <p className="lead">
          Every exam has <b>one complete free test in each section</b>: a previous-year paper, a full-length mock and a
          topic-wise test, in the real pattern and time, with score, answers and solutions. Log in to take them.
        </p>
        <ol className="flow">
          <li><span>1</span>Log in (free account)</li>
          <li><span>2</span>Take a free test in each section</li>
          <li><span>3</span>{early && early.left > 0 ? `Every other test is free too, for the first ${early.total} students` : "Unlock every other test of your exam with one pack"}</li>
        </ol>
      </section>
      <DailyMockCard initial={mock} />
      <p className="small">No account yet? <Link href="/try">Try 10 questions without signing up →</Link></p>
      {failed ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <DemoBrowser exams={exams} tests={tests} packs={packs} signedIn={signedIn} />
      )}
      <BackToTop />
    </>
  );
}
