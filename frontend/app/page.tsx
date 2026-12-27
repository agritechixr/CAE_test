import { cookies } from "next/headers";
import Link from "next/link";
import AdminStats from "@/components/AdminStats";
import BackToTop from "@/components/BackToTop";
import { api, type EarlyOffer, type LaunchOffer, type PublicNotice, type PublicPack, type PublicTest } from "@/lib/api";
import { byCategory, loadExams, type ExamInfo } from "@/lib/examinfo";

/** "3 PYQ papers · 11 full mocks": only the parts an exam actually has. */
import ExamArt from "@/components/ExamArt";
import { packChips } from "@/lib/packchips";
import HeroArt from "@/components/HeroArt";
import Icon from "@/components/Icon";
import DailyMockCard from "@/components/DailyMockCard";
import DailyQuizCard from "@/components/DailyQuizCard";
import ExamNotices from "@/components/ExamNotices";
import NewsFeed from "@/components/NewsFeed";
import ResearchSection from "@/components/ResearchSection";
import type { PublicPaper } from "@/lib/research";
import type { PublicNews } from "@/lib/news";
import OfferBanner, { rupees } from "@/components/OfferBanner";
import NotifyButton from "@/components/NotifyButton";
import StudentReviews from "@/components/StudentReviews";
import type { PublicReview } from "@/lib/insights";

export const dynamic = "force-dynamic";

const FEATURES = [
  { icon: "book" as const, href: "/syllabus", title: "Syllabus and exam pattern",
    text: "Every exam's official syllabus, topic by topic, with questions, marks, time and negative marking." },
  { icon: "scroll" as const, href: "/papers", title: "Previous-year papers (PYQ)",
    text: "Real past papers as timed tests in the exam's own pattern, with answers and worked solutions." },
  { icon: "file" as const, href: "/mock-tests", title: "Mock tests",
    text: "Full-length tests in the exam pattern, and short topic-wise tests to practise one subject at a time." },
  { icon: "chart" as const, href: "/student/performance", title: "Result and analysis",
    text: "Score, section-wise marks, strong and weak topics, progress over attempts, and a review of every question." },
];

export default async function Home() {
  const signedIn = (await cookies()).has("session"); // no "sign up free" for someone who has
  const data = await loadExams();
  const failed = !data;
  const exams: ExamInfo[] = data?.exams ?? [];
  const tests: PublicTest[] = data?.tests ?? [];
  const papers = tests.filter((t) => t.kind === "previous_year");
  const mocks = tests.filter((t) => t.kind !== "previous_year");
  const pyqQuestions = papers.reduce((n, t) => n + t.question_count, 0);
  const [packs, offer, early, notices, reviews, news, research] = await Promise.all([
    api.packs().catch((): PublicPack[] => []),
    api.offer().catch((): LaunchOffer | null => null),
    api.earlyOffer().catch((): EarlyOffer | null => null),
    api.notices().catch((): PublicNotice[] => []),
    api.reviews().catch((): PublicReview[] => []),
    api.latestNews().catch((): PublicNews[] => []),
    api.researchFeatured().catch((): PublicPaper[] => []),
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
            {exams.length > 0 && (
              <ul className="hero-exams" aria-label="Exams covered">
                {exams.map((e) => <li key={e.code}><Link href={`/mock-tests/${e.code}`}>{e.short_name}</Link></li>)}
              </ul>
            )}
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

      {!(signedIn && early && early.left > 0) && <OfferBanner offer={offer} packs={packs} early={early} />}

      <ExamNotices notices={notices} />
      <NewsFeed items={news} />
      <ResearchSection papers={research} />
      <NotifyButton />

      <DailyMockCard />
      <DailyQuizCard />

      <section>
        <h2>What we provide</h2>
        <div className="features">
          {FEATURES.map((f) => (
            <Link className="card feature lift" key={f.title} href={f.href}>
              <span className="feature-icon"><Icon name={f.icon} size={26} /></span>
              <h3>{f.title}</h3>
              <p className="muted small">{f.text}</p>
            </Link>
          ))}
        </div>
      </section>

      {failed ? (
        <div className="notice">Exams and tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <section id="exams" className="home-section">
          <h2>Choose your exam</h2>
          <p className="muted small exam-cards-lead">One pack per exam: every test of that exam for 12 months.</p>
          <div className="xc-grid">
            {byCategory(exams).flatMap(([category, list]) => list.map((e) => {
              const pack = packs.find((p) => p.exam_code === e.code && !p.is_free && p.price_paise > 0);
              const { chips, coming } = packChips(pack);
              return (
                <div key={e.code} className="xc-card xc-link">
                  <Link href={`/mock-tests/${e.code}`} className="xc-art" aria-label={`${e.short_name} tests`}>
                    <ExamArt code={e.code} label="" /><b>{e.short_name}</b>
                  </Link>
                  <span className="xc-body">
                    <span className="xc-tag">{category.replace(/ examinations?$/i, "")}</span>
                    <span className="xc-name">{e.name}</span>
                    {chips.length > 0 && (
                      <span className="xc-counts">{chips.map(([n, l]) => <span key={l}><b>{n}</b> {l}</span>)}
                        {coming > 0 && <span className="xc-coming" title="Released week by week; included in the pack">+{coming} coming</span>}</span>
                    )}
                    <span className="xc-links">
                      <Link href={`/mock-tests/${e.code}`}>Mock tests →</Link>{" "}
                      <Link href={`/syllabus/${e.code}`}>Syllabus →</Link>
                    </span>
                    {pack && (
                      <Link className="xc-foot xc-buy" href={`/series/${pack.slug}`}>
                        <span className="xc-price">
                          {pack.offer_price_paise != null && <s>{rupees(pack.price_paise)}</s>}
                          <b>{rupees(pack.offer_price_paise ?? pack.price_paise)}</b>
                        </span>
                        <span className="xc-open">View pack →</span>
                      </Link>
                    )}
                  </span>
                </div>
              );
            }))}
          </div>
        </section>
      )}

      <StudentReviews items={reviews} />

      <section className="home-section">
        <h2>How it works</h2>
        <ol className="steps">
          <li><b>Create a free account</b><span>Sign up with your name, email and mobile number.</span></li>
          <li><b>Pick your exam and a test</b><span>A previous-year paper, a full-length mock or a topic test.</span></li>
          <li><b>Take it like the real exam</b><span>Timer, question palette, mark for review, negative marking.</span></li>
          <li><b>Review and improve</b><span>Answers with solutions, and your strong and weak topics.</span></li>
        </ol>
        <p className="muted small"><Link href="/sample-result">See a sample result report</Link> ·{" "}
          <Link href="/about">Who makes the questions</Link></p>
      </section>
      <BackToTop />
    </>
  );
}
