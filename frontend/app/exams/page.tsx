import Link from "next/link";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ExamsPage() {
  const categories = await api.categories();
  return (
    <>
      <h1>Examinations</h1>
      <p className="muted">Choose an examination to see its pattern and syllabus.</p>
      {categories.map((c) => (
        <section key={c.code}>
          <h2>{c.name}</h2>
          {c.description && <p className="muted">{c.description}</p>}
          <div className="grid">
            {c.examinations.map((e) => (
              <div className="card" key={e.code}>
                <Link className="stretch" href={`/exams/${e.code}`}>
                  <h3>{e.short_name}</h3>
                  <div className="muted">{e.name}</div>
                  {e.conducting_body && <div className="muted">{e.conducting_body}</div>}
                </Link>
              </div>
            ))}
          </div>
        </section>
      ))}
    </>
  );
}
