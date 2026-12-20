import type { Metadata } from "next";
import Link from "next/link";
import { ContactBlock, PolicyPage, SITE } from "@/components/Policy";

export const metadata: Metadata = {
  title: "About us: who writes the questions",
  description: "How the questions, previous-year papers and solutions on AgriEngg Mock Tests are made and checked.",
};

export default function About() {
  return (
    <PolicyPage title="About us">
      <p>{SITE} is an independent website for students preparing for Agricultural Engineering examinations: GATE AG,
        ICAR PG and ICAR Technical Assistant, BPSC, RPSC and UPPSC Assistant Engineer, CWC and others. It is not run by,
        or connected with, any examination body, coaching institute or publisher.</p>

      <h2>Where the questions come from</h2>
      <ul>
        <li><b>Previous-year papers</b> are taken from the papers that the exam bodies publish. The answers follow the
          official answer key where one exists; the worked solutions are written by us.</li>
        <li><b>Mock and chapter tests</b> are written by us, in our own words, topic by topic from each exam&apos;s
          official syllabus. Facts and standard formulas are the same as in any textbook; the questions, numbers and
          explanations are our own.</li>
        <li>Each full-length mock follows the exam&apos;s real pattern: number of questions, sections, time, marks and
          negative marking, and the weight each subject usually gets.</li>
      </ul>

      <h2>How questions are checked</h2>
      <ol>
        <li>Every question is checked by hand before it is published: the stem, every option, the answer and the solution.</li>
        <li>Numerical answers are worked out again, and accept a small range where rounding can differ, as in GATE.</li>
        <li>Every question in a result has a <b>Report</b> button. A reported question is looked at again; if it is
          wrong, it is corrected, and in tests already taken its marks are given to everyone (bonus) or it is left out,
          and scores are recalculated.</li>
        <li>How hard a question is (easy, medium or hard) is measured from students&apos; real attempts: how many got it
          right, how many skipped it and how long they took.</li>
      </ol>

      <h2>What you get after a test</h2>
      <p>Your score, rank and percentile, marks by section, subject and difficulty, your weak topics with the chapter
        tests to practise them, the topper&apos;s answer and time for each question, and the questions where you spent
        too long. <Link href="/sample-result">See a sample result report</Link>.</p>

      <h2>Reviews</h2>
      <p>Reviews on the home page are written by students who have finished at least one test here. They are shown as
        written, after a check for spam; we do not write, edit or pay for reviews.</p>

      <h2>Contact</h2>
      <p>Found a mistake, or have a suggestion? Use the Report button on the question, or write to us:</p>
      <ContactBlock />
    </PolicyPage>
  );
}
