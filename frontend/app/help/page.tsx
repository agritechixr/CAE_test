import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import TileArt from "@/components/TileArt";

export const metadata: Metadata = {
  title: "Help: how to use AgriEngg",
  description: "How to find your exam's syllabus and tests: choose the exam, the paper (and group), then Syllabus or Tests. "
    + "What happens during and after a test, and how free tests and packs work.",
  alternates: { canonical: "./", languages: { en: "/help", hi: "/help/hi" } },
};

// The example path is a real one, so every box opens the page it describes.
const EX = "/exams/ICAR_T3_T4";
const PAPER = `${EX}/mains-paper-ii-agriculture`;
const TESTS = "/mock-tests/ICAR_T3_T4/full"; // the exam's full mocks, paper by paper, with the Mains groups

type Step = { n: number; title: string; text: string; example: string; href: string; skip?: string };
const STEPS: Step[] = [
  { n: 1, title: "Choose your exam", text: "Every exam is a card: ICAR PG, GATE AG, ICAR T-3/T-4, CWC, BPSC, RPSC, UPPSC, UPSSSC JE, MPESB, NSC, OICL.",
    example: "ICAR T-3/T-4", href: "/exams" },
  { n: 2, title: "Choose your paper", text: "Open the exam's Syllabus or Mock tests tab, then pick the paper: Prelims, Paper 1, Paper 2, General subjects …",
    example: "Mains (Paper II)", href: TESTS, skip: "Skipped when the exam has only one paper (GATE AG, ICAR PG, CWC)." },
  { n: 3, title: "Choose your group", text: "Only where a paper is set separately for each functional group.",
    example: "Agriculture", href: TESTS, skip: "Only ICAR T-3/T-4 Mains has groups." },
];

export default function HelpPage() {
  return (
    <>
      <div className="list-head">
        <h1><Icon name="pin" size={28} className="accent" /> How to use AgriEngg</h1>
        <p className="muted">Every exam works the same way: pick the exam, then the paper, then read the syllabus or
          take tests. The <span className="flow-ex-key">green boxes</span> below open a real example:
          ICAR T-3/T-4 › Mains (Paper II) › Agriculture.</p>
        <p className="small">Shortcut: the <Link href="/syllabus">Syllabus</Link> and <Link href="/mock-tests">Mock tests</Link> entries
          in the menu go the same way and open straight to one or the other.</p>
        <p className="small"><Link href="/help/hi" lang="hi">हिंदी में पढ़ें →</Link></p>
      </div>

      <section className="howto-flow" aria-label="How to find your syllabus and tests">
        {STEPS.map((s) => (
          <div key={s.n} className="flow-row">
            <div className="flow-step card">
              <span className="flow-n">{s.n}</span>
              <div>
                <h3>{s.title}</h3>
                <p className="muted small">{s.text}</p>
                {s.skip && <p className="small flow-skip">{s.skip}</p>}
              </div>
              <Link className="flow-ex" href={s.href}>{s.example} →</Link>
            </div>
            <span className="flow-arrow" aria-hidden>↓</span>
          </div>
        ))}

        <div className="flow-step card">
          <span className="flow-n">4</span>
          <div><h3>Two ways in</h3><p className="muted small">Every paper has the same two options.</p></div>
        </div>
        <span className="flow-arrow" aria-hidden>↓</span>
        <div className="flow-split">
          <div className="flow-branch card tone-0">
            <TileArt name="syllabus" />
            <h3><Icon name="book" size={20} className="accent" /> Syllabus</h3>
            <ul className="small">
              <li>The exam pattern on top: questions, marks, time and negative marking</li>
              <li>Each broad topic opens into its detailed topics</li>
              <li><b>Practise this topic →</b> takes you to that topic&apos;s tests</li>
            </ul>
            <Link className="flow-ex" href={`${PAPER}/syllabus`}>Agriculture syllabus →</Link>
          </div>
          <div className="flow-branch card tone-1">
            <TileArt name="tests" />
            <h3><Icon name="file" size={20} className="accent" /> Tests</h3>
            <ul className="small">
              <li><b>Previous-year papers (PYQ)</b>: real papers, newest first</li>
              <li><b>Full-length mock tests</b>: the whole paper in the real pattern and time</li>
              <li><b>Chapter-wise tests</b>: grouped by the broad topics of the syllabus, then one topic at a time</li>
            </ul>
            <Link className="flow-ex" href={`${PAPER}/tests`}>Agriculture tests →</Link>
          </div>
        </div>
        <p className="small muted flow-note">A breadcrumb at the top of every page (Exams › ICAR T-3/T-4 › Mains (Paper II) ›
          Agriculture › Tests) takes you back to any step. Next time, the site offers to open the paper you used last.
          Logged in, press <b>Make this my paper</b> on your paper&apos;s page: it then opens straight from the Exams page and
          your dashboard, on every device.</p>
      </section>

      <div className="grid help-grid">
        <section className="card">
          <h2><Icon name="timer" size={20} className="accent" /> During a test</h2>
          <ul className="small">
            <li>The test opens in <b>full screen</b>. Copying, selecting text and right-click are off; trying them shows a warning at the top.</li>
            <li>Pressing <b>Esc</b> warns you and offers to <b>pause</b> the test; the clock stops until you resume from <b>My tests</b>, as often as you need.</li>
            <li>The question palette shows answered, not answered and <b>marked for review</b> questions; jump to any of them.</li>
            <li>GATE tests have the <b>scientific calculator</b>, as in the real exam.</li>
            <li>Tests that are also in Hindi have an <b>English / हिन्दी</b> switch at the top.</li>
            <li>Where the real exam times each section separately (CWC), each section has its own clock and the next one opens when it ends.</li>
          </ul>
        </section>
        <section className="card">
          <h2><Icon name="chart" size={20} className="accent" /> After a test</h2>
          <ul className="small">
            <li>Your score, rank and percentile at once.</li>
            <li>Every question with the right answer and an explanation.</li>
            <li>Subjects you are strong in and subjects to work on, and the time you spent.</li>
            <li>Save questions to practise again from <Link href="/student/saved">Saved questions</Link>.</li>
          </ul>
          <p className="small"><Link href="/sample-result">See a sample result report →</Link></p>
        </section>
        <section className="card">
          <h2><Icon name="gift" size={20} className="accent" /> Free tests and packs</h2>
          <ul className="small">
            <li>Every exam has free tests, marked <span className="chip free">Free</span>; just sign in to take them.</li>
            <li>Many locked tests have a short <b>free demo</b> to try first.</li>
            <li>One pack unlocks all the tests of an exam; its price and validity are shown on the exam&apos;s Tests page.</li>
          </ul>
          <p className="small"><Link href="/demo">Free tests →</Link> · <Link href="/series">Test series →</Link></p>
        </section>
        <section className="card">
          <h2><Icon name="message" size={20} className="accent" /> Need help?</h2>
          <ul className="small">
            <li>Forgot your password? <Link href="/forgot-password">Reset it here</Link>.</li>
            <li>Found a wrong answer? Use <b>Report a problem</b> on the question; we check every report.</li>
            <li>Anything else: <Link href="/contact">contact us</Link>.</li>
          </ul>
        </section>
      </div>
    </>
  );
}
