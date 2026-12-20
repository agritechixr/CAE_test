import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";

export const metadata: Metadata = {
  title: "Sample result report",
  description: "An example of the result and analysis a student sees after a mock test: score, rank, subjects, difficulty, topper comparison and time.",
};

// Example data, made up to show the layout. Not a real student or a real test.
const SUBJECTS = [
  ["Farm Machinery and Power", 18, 12, 4, 2, "15.3 / 24", "75%", "Strong"],
  ["Soil and Water Conservation", 16, 8, 5, 3, "8.7 / 21", "62%", "Average"],
  ["Processing and Dairy", 14, 5, 6, 3, "3.0 / 18", "45%", "Needs work"],
  ["General Aptitude", 10, 7, 2, 1, "9.3 / 15", "78%", "Strong"],
] as const;
const LEVELS = [
  ["Easy", 20, 16, 3, 1, "88%"],
  ["Medium", 26, 13, 9, 4, "59%"],
  ["Hard", 12, 3, 5, 4, "38%"],
] as const;
const SLOW = [
  ["Q27", "Hard", "6m 40s", "2m 10s", "1m 50s", "Wrong"],
  ["Q41", "Medium", "5m 05s", "2m 30s", "2m 05s", "Correct"],
  ["Q12", "Easy", "3m 20s", "1m 05s", "0m 50s", "Wrong"],
] as const;

export default function SampleResult() {
  return (
    <>
      <p className="muted breadcrumb"><Link href="/">Home</Link> › Sample result report</p>
      <div className="demo-banner">
        <div><b>This is an example.</b> The numbers below are made up to show what the report looks like; they are not a
          real student&apos;s result.</div>
        <Link className="button small" href="/demo">Take a free test <Icon name="arrowRight" size={16} /></Link>
      </div>
      <h1>GATE AG full-length mock (example)</h1>
      <p className="muted">What you see a moment after you submit a test.</p>

      <div className="stats">
        <div className="stat"><span>Score</span><b>36.3 <small>/ 78</small></b><span>46.5%</span></div>
        <div className="stat"><span>Rank</span><b>14 <small>/ 120</small></b><span>89.1 percentile</span></div>
        <div className="stat"><span>Accuracy</span><b>65%</b><span>32 right · 17 wrong · 9 skipped</span></div>
        <div className="stat"><span>Time taken</span><b>2h 48m</b><span>average 2h 35m</span></div>
      </div>

      <h2>Subjects</h2>
      <div className="table-wrap card">
        <table>
          <thead><tr><th>Subject</th><th>Questions</th><th>Correct</th><th>Wrong</th><th>Not answered</th><th>Marks</th><th>Accuracy</th><th>Level</th></tr></thead>
          <tbody>{SUBJECTS.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
        </table>
      </div>

      <h2>Easy, medium and hard questions</h2>
      <div className="table-wrap card">
        <table>
          <thead><tr><th>Level</th><th>Questions</th><th>Correct</th><th>Wrong</th><th>Not answered</th><th>Accuracy</th></tr></thead>
          <tbody>{LEVELS.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
        </table>
        <p className="hint">Three wrong answers on easy questions cost more rank than the hard ones: get those right first.</p>
      </div>

      <h2>Questions where you spent too long</h2>
      <div className="table-wrap card">
        <table>
          <thead><tr><th>Question</th><th>Level</th><th>Your time</th><th>Average</th><th>Topper</th><th>Result</th></tr></thead>
          <tbody>{SLOW.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
        </table>
      </div>

      <h2>Every question, with the topper&apos;s answer</h2>
      <div className="card review incorrect">
        <div className="row-between">
          <b>Question 27</b>
          <span className="small"><span className="difficulty hard">Hard</span> <span className="outcome incorrect">✗ Wrong</span> · −0.67 / 2</span>
        </div>
        <div className="muted small">Soil and Water Conservation › Hydrology</div>
        <p>A catchment of 2.4 km² receives 50 mm of rain in 2 hours. If the runoff coefficient is 0.4, the peak runoff
          rate (m³/s) by the rational method is ____ (example question)</p>
        <p className="muted small">Your time 6m 40s · average 2m 10s · 41% of students got it right</p>
        <p className="topper-line small"><Icon name="award" size={15} /> Topper: <b>6.67</b> <span className="outcome correct">(correct)</span> in 1m 50s · you: <b>16.67</b> in 6m 40s</p>
        <details><summary>Solution</summary><p>Intensity i = 50/2 = 25 mm/h. Q = C·i·A/3.6 = 0.4 × 25 × 2.4 / 3.6 = 6.67 m³/s.</p></details>
      </div>
      <p className="muted small">Also in every report: section-wise marks, your weak topics with the chapter tests to
        practise them, the leaderboard, a score chart of all students and your progress across attempts.</p>
      <p><Link className="button" href="/demo">Try a free test</Link> <Link className="button secondary" href="/about">How questions are made</Link></p>
    </>
  );
}
