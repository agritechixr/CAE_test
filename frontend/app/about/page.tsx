import type { Metadata } from "next";
import Link from "next/link";
import Icon, { type IconName } from "@/components/Icon";
import { ContactBlock, SITE } from "@/components/Policy";
import { api } from "@/lib/api";
import { loadExams } from "@/lib/examinfo";

export const revalidate = 600;

export const metadata: Metadata = {
  title: "About us: what AgriEngg provides",
  description: "Everything on AgriEngg Mock Tests for Agricultural Engineering exams: previous-year papers with solutions, "
    + "full-length mocks on the real pattern, chapter-wise tests, syllabus, daily quiz, detailed results, Hindi medium, "
    + "exam notifications and preparation guides. How the questions are written and checked.",
};

type Offer = { icon: IconName; title: string; text: React.ReactNode; href: string; link: string };

const OFFERS: Offer[] = [
  { icon: "scroll", title: "Previous-year papers (PYQ)", href: "/papers", link: "Browse papers",
    text: "Real past papers of each exam as timed tests, in the exam's own pattern, with answers and our worked solutions." },
  { icon: "file", title: "Full-length mock tests", href: "/mock-tests", link: "See mock tests",
    text: "Complete papers on the official pattern: same number of questions, sections, time, marks and negative marking, with subjects weighted as in the real exam. New mocks open week by week." },
  { icon: "target", title: "Chapter-wise tests", href: "/mock-tests", link: "Pick a chapter",
    text: "Short tests for one chapter at a time (farm machinery, irrigation, soil and water conservation, processing, renewable energy and more), plus General Studies, Hindi, English and aptitude where the exam has them." },
  { icon: "book", title: "Syllabus and exam pattern", href: "/syllabus", link: "Open the syllabus",
    text: "Each exam's official syllabus subject by subject and topic by topic, with the pattern: papers, questions, marks, time and marking." },
  { icon: "chart", title: "Detailed results", href: "/sample-result", link: "See a sample report",
    text: "Score, rank and percentile; marks by section, subject and difficulty; weak topics with the tests to practise them; the topper's answer and time on every question; and a full review with solutions." },
  { icon: "flame", title: "Daily quiz", href: "/daily-quiz", link: "Today's quiz",
    text: "Five previous-year questions with solutions every day. Free, no login needed." },
  { icon: "megaphone", title: "Exam notifications", href: "/notices", link: "Latest notices",
    text: "Dates, forms, admit cards and results from the official exam websites, checked before they are shown, with a link to the official notice." },
  { icon: "award", title: "Preparation guides", href: "/guides", link: "Read the guides",
    text: "For each exam: what is asked, how marks are spread, how to plan, and which tests to take when." },
];

const SCREEN: [IconName, string][] = [
  ["clock", "A timer and question palette like the real computer-based test; answers are saved as you go, even if the connection drops."],
  ["pause", "Pause a test and resume it later from My tests."],
  ["calculator", "The on-screen scientific calculator and numeric keypad in GATE, as in the real exam."],
  ["timer", "Separately timed sections where the exam has them (CWC): the clock of the open section runs, the others wait."],
  ["message", "Hindi medium in BPSC, RPSC and UPPSC tests: switch between English and हिन्दी on the test screen (being added test by test)."],
  ["alert", "Every question has a Report button. A wrong question is corrected and everyone's marks are recalculated."],
];

export default async function About() {
  const [data, packs, early] = await Promise.all([loadExams(true).catch(() => null), api.packs().catch(() => []),
    api.earlyOffer().catch(() => null)]);
  const exams = data?.exams ?? [];
  const count = (code: string) => (data?.tests ?? []).filter((t) => t.exam_code === code).length;
  const pack = packs.find((p) => !p.is_free && p.price_paise > 0);
  const price = early && early.left > 0 ? `free for the first ${early.total} students` : pack ? `₹${Math.round((pack.offer_price_paise ?? pack.price_paise) / 100).toLocaleString("en-IN")}` : null;

  return (
    <article className="policy about">
      <p className="muted breadcrumb"><Link href="/">Home</Link> › About us</p>
      <h1>About {SITE}</h1>
      <p className="about-lead">{SITE} is a practice website for students preparing for <b>Agricultural Engineering
        examinations</b>: previous-year papers, full-length mock tests and chapter-wise tests on each exam&apos;s real pattern,
        with a detailed result after every test. It is independent: not run by, or connected with, any examination body,
        coaching institute or publisher.</p>

      <h2>Exams covered</h2>
      {exams.length > 0 ? (
        <ul className="about-exams">
          {exams.map((e) => (
            <li key={e.code}>
              <Link href={`/mock-tests/${e.code}`}><b>{e.short_name}</b></Link>
              <span className="muted small"> {e.name}{count(e.code) ? ` · ${count(e.code)} tests` : ""}</span>
            </li>
          ))}
        </ul>
      ) : <p><Link href="/exams">See all exams</Link></p>}

      <h2>What we provide</h2>
      <div className="about-grid">
        {OFFERS.map((o) => (
          <div key={o.title} className="card about-card">
            <span className="about-icon"><Icon name={o.icon} size={20} /></span>
            <h3>{o.title}</h3>
            <p>{o.text}</p>
            <Link href={o.href}>{o.link} →</Link>
          </div>
        ))}
      </div>

      <h2>On the test screen</h2>
      <ul className="about-list">
        {SCREEN.map(([icon, text]) => <li key={text}><Icon name={icon} size={17} /> <span>{text}</span></li>)}
      </ul>

      <h2>Free and paid</h2>
      <ul>
        <li><b>Free for everyone:</b> one test of each kind for every exam, the daily quiz, the syllabus and pattern pages,
          notifications and guides. <Link href="/demo">Try a free test</Link>.</li>
        <li><b>One pack per exam</b>{price ? <> ({price})</> : null}: every test of that exam{early && early.left > 0 ? "" : " for 12 months"}, including
          the new mocks added every month. <Link href="/series">See the packs</Link>.</li>
        <li>Use it on a phone or computer; it can be installed like an app and can notify you of new tests and exam notices.</li>
      </ul>

      <h2>Where the questions come from</h2>
      <ul>
        <li><b>Previous-year papers</b> are taken from the papers that the exam bodies publish. The answers follow the
          official answer key where one exists; the worked solutions are written by us.</li>
        <li><b>Mock and chapter tests</b> are written by us, in our own words, topic by topic from each exam&apos;s
          official syllabus. Facts and standard formulas are the same as in any textbook; the questions, numbers and
          explanations are our own.</li>
      </ul>

      <h2>How questions are checked</h2>
      <ol>
        <li>Every question is checked before it is published: the stem, every option, the answer and the solution.</li>
        <li>Numerical answers are worked out again, and accept a small range where rounding can differ, as in GATE.</li>
        <li>A reported question is looked at again; if it is wrong, it is corrected, and in tests already taken its marks
          are given to everyone (bonus) or it is left out, and scores are recalculated.</li>
        <li>How hard a question is (easy, medium or hard) is measured from students&apos; real attempts.</li>
      </ol>

      <h2>Reviews</h2>
      <p>Reviews on the home page are written by students who have finished at least one test here. They are shown as
        written, after a check for spam; we do not write, edit or pay for reviews.</p>

      <h2>Contact</h2>
      <p>Found a mistake, or have a suggestion? Use the Report button on the question, or write to us:</p>
      <ContactBlock />
    </article>
  );
}
