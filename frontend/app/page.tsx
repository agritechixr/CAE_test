import { cookies } from "next/headers";
import Link from "next/link";
import AdminStats from "@/components/AdminStats";
import BackToTop from "@/components/BackToTop";
import { api, type EarlyOffer, type LaunchOffer, type PublicNotice, type PublicPack, type PublicTest } from "@/lib/api";
import { byCategory, loadExams, type ExamInfo } from "@/lib/examinfo";

import ExamArt from "@/components/ExamArt";
import { packChips } from "@/lib/packchips";
import HeroArt from "@/components/HeroArt";
import Icon from "@/components/Icon";
import DailyQuizCard from "@/components/DailyQuizCard";
import ExamNotices from "@/components/ExamNotices";
import OfferBanner from "@/components/OfferBanner";
import StudentReviews from "@/components/StudentReviews";
import type { PublicReview } from "@/lib/insights";

export const dynamic = "force-dynamic";

const HOME_NOTICES = 3; // the rest are on /notices

export default async function Home() {
  const signedIn = (await cookies()).has("session"); // no "sign up free" for someone who has
  const data = await loadExams();
  const failed = !data;
  const exams: ExamInfo[] = data?.exams ?? [];
  const tests: PublicTest[] = data?.tests ?? [];
  const papers = tests.filter((t) => t.kind === "previous_year");
  const mocks = tests.filter((t) => t.kind !== "previous_year");
  const pyqQuestions = papers.reduce((n, t) => n + t.question_count, 0);
  const [packs, offer, early, notices, reviews] = await Promise.all([
    api.packs().catch((): PublicPack[] => []),
    api.offer().catch((): LaunchOffer | null => null),
    api.earlyOffer().catch((): EarlyOffer | null => null),
    api.notices().catch((): PublicNotice[] => []),
    api.reviews().catch((): PublicReview[] => []),
  ]);

  return (
    <>
      {!signedIn && early && early.left > 0 && (
        <Link className="early-strip" href="/signup">
          <span className="early-strip-tag"><Icon name="gift" size={16} /> 100% FREE</span>
          <span>Every test of every exam free for the <b>first {early.total} students</b>, for 12 months.</span>
          <span className="early-strip-left"><b>{early.left}</b> of {early.total} places left · Sign up free
            <Icon name="arrowRight" size={16} /></span>
        </Link>
      )}
      <section className="hero">
        <div className="hero-main">
          <div className="hero-text">
            <span className="hero-badge"><Icon name="target" size={15} /> For Agricultural Engineering aspirants</span>
            <h1>Prepare for Agricultural Engineering exams</h1>
            <p className="lead">
              GATE AG, ICAR PG, BPSC, RPSC, UPPSC and other Agricultural Engineering exams in one place: the syllabus,
              previous-year papers and mock tests in the real exam pattern.
            </p>
            <div className="actions">
              <a className="button" href="#exams">Choose your exam <Icon name="arrowRight" size={18} /></a>
              <Link className="button secondary" href="/demo"><Icon name="gift" size={18} /> Free tests</Link>
            </div>
          </div>
          <HeroArt />
        </div>
        {!failed && (
          <AdminStats stats={[
            { value: exams.length, label: "exams covered" },
            { value: papers.length, label: "previous-year papers" },
            { value: pyqQuestions, label: "solved PYQs" },
            { value: mocks.length, label: "mock & practice tests" },
          ]} />
        )}
      </section>

      {failed ? (
        <div className="notice">Exams and tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <section id="exams" className="home-section">
          <h2>Choose your exam</h2>
          <div className="xc-grid home-exams">
            {byCategory(exams).flatMap(([, list]) => list.map((e) => {
              const { chips } = packChips(packs.find((p) => p.exam_code === e.code && !p.is_free && p.price_paise > 0));
              return (
                <Link key={e.code} href={`/mock-tests/${e.code}`} className="xc-card" title={e.name}>
                  <span className="xc-art"><ExamArt code={e.code} label="" /><b>{e.short_name}</b></span>
                  <span className="xc-body">
                    <span className="muted small">{chips.map(([n, l]) => `${n} ${l}`).join(" · ") || e.name}</span>
                    <span className="xc-open">View tests →</span>
                  </span>
                </Link>
              );
            }))}
          </div>
        </section>
      )}

      <DailyQuizCard />
      {!(early && early.left > 0) && <OfferBanner offer={offer} packs={packs} early={early} />}
      <ExamNotices notices={notices.slice(0, HOME_NOTICES)} />
      <StudentReviews items={reviews} />

      <p className="home-more small">
        <Link href="/help">How it works</Link> · <Link href="/syllabus">Syllabus</Link> · <Link href="/papers">Previous-year papers</Link> ·{" "}
        <Link href="/current-affairs">Agriculture news</Link> · <Link href="/research">Research papers</Link> ·{" "}
        <Link href="/sample-result">Sample result</Link>
      </p>
      <BackToTop />
    </>
  );
}
