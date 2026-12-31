import { cookies } from "next/headers";
import Link from "next/link";
import BackToTop from "@/components/BackToTop";
import { api, type EarlyOffer, type LaunchOffer, type PublicNotice, type PublicPack } from "@/lib/api";
import { byCategory, loadExams, type ExamInfo } from "@/lib/examinfo";

import ExamArt from "@/components/ExamArt";
import ExamDatesTable from "@/components/ExamDatesTable";
import { packChips } from "@/lib/packchips";
import Icon from "@/components/Icon";
import DailyQuizCard from "@/components/DailyQuizCard";
import MagazineCards from "@/components/MagazineCards";
import { loadIssues } from "@/lib/magazine";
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
  const [packs, offer, early, notices, reviews, issues] = await Promise.all([
    api.packs().catch((): PublicPack[] => []),
    api.offer().catch((): LaunchOffer | null => null),
    api.earlyOffer().catch((): EarlyOffer | null => null),
    api.notices().catch((): PublicNotice[] => []),
    api.reviews().catch((): PublicReview[] => []),
    loadIssues(),
  ]);

  return (
    <>
      {!signedIn && early && early.left > 0 && (
        <Link className="early-strip" href="/signup">
          <span className="early-strip-tag"><Icon name="gift" size={16} /> 100% FREE</span>
          <span>Every test of every exam free for the <b>first {early.total} students</b>.</span>
          <span className="early-strip-left"><b>{early.left}</b> of {early.total} places left · Sign up free
            <Icon name="arrowRight" size={16} /></span>
        </Link>
      )}
      <h1 className="home-title">Prepare for Agricultural Engineering exams</h1>
      <ExamDatesTable names={Object.fromEntries(exams.map((e) => [e.code, e.short_name]))} />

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
      {issues.daily.length > 0 && (
        <section className="home-section">
          <h2>Agriculture current affairs</h2>
          <MagazineCards issues={issues} />
        </section>
      )}
      {!(early && early.left > 0) && <OfferBanner offer={offer} packs={packs} early={early} />}
      <ExamNotices notices={notices.slice(0, HOME_NOTICES)} />
      <StudentReviews items={reviews} />

      <section className="home-about">
        <h2>Agriculture engineering tests online</h2>
        <p>AgriEngg helps you prepare for agricultural engineering exams: take a <Link href="/mock-tests/GATE_AG">GATE AG mock test</Link>,
          an <Link href="/mock-tests/ICAR_PG">ICAR PG</Link> or <Link href="/mock-tests/ICAR_T3_T4">ICAR T-3/T-4</Link> test, or
          practise for state exams such as <Link href="/mock-tests/BPSC_AE">BPSC</Link>, <Link href="/mock-tests/UPPSC_AE">UPPSC</Link>{" "}
          and <Link href="/mock-tests/RPSC_AE">RPSC</Link>. There are full mock tests in the exam pattern, chapter-wise tests
          and <Link href="/pyq">previous-year questions with solutions</Link>. Every exam has <Link href="/demo">free tests</Link> to start with.</p>
      </section>

      <p className="home-more small">
        <Link href="/help">How it works</Link> · <Link href="/syllabus">Syllabus</Link> · <Link href="/papers">Previous-year papers</Link> ·{" "}
        <Link href="/current-affairs">Agriculture news</Link> · <Link href="/research">Research papers</Link> ·{" "}
        <Link href="/sample-result">Sample result</Link>
      </p>
      <BackToTop />
    </>
  );
}
