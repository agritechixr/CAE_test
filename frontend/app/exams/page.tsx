import Link from "next/link";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ExamsPage() {
  const exams = await api.examinations();
  return (
    <>
      <h1>Examinations</h1>
      <p className="muted">Choose an examination to see its pattern and syllabus.</p>
      <div className="grid">
        {exams.map((e) => (
          <div className="card" key={e.code}>
            <Link className="stretch" href={`/exams/${e.code}`}>
              <h3>{e.short_name}</h3>
              <div className="muted">{e.name}</div>
              {e.conducting_body && <div className="muted">{e.conducting_body}</div>}
            </Link>
          </div>
        ))}
      </div>
    </>
  );
}
