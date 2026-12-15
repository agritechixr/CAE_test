import Link from "next/link";

export default function Home() {
  return (
    <>
      <h1>Agricultural Engineering mock tests</h1>
      <p className="muted">
        Computer-based mock tests, previous-year papers and topic-wise practice for GATE AG, ICAR PG, BPSC and state
        Agricultural Engineering examinations.
      </p>
      <p><Link href="/exams">Browse examinations and syllabus →</Link></p>
    </>
  );
}
