"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, auth } from "@/lib/auth";
import type { ExamCategory } from "@/lib/api";
import { useRequireUser } from "@/lib/useUser";

export default function ChooseExamsPage() {
  const { user } = useRequireUser();
  const router = useRouter();
  const [categories, setCategories] = useState<ExamCategory[] | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [primary, setPrimary] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/v1/exam-categories").then((r) => r.json()).then(setCategories).catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    if (user) {
      setSelected(user.exam_codes);
      setPrimary(user.primary_exam);
    }
  }, [user]);

  function toggle(code: string) {
    const next = selected.includes(code) ? selected.filter((c) => c !== code) : [...selected, code];
    setSelected(next);
    if (!next.includes(primary ?? "")) setPrimary(next[0] ?? null);
  }

  async function save() {
    setBusy(true);
    setError(null);
    try {
      await auth.selectExams(selected, primary);
      router.push("/student");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your examinations.");
      setBusy(false);
    }
  }

  if (!user || !categories) return <p className="muted">Loading…</p>;

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">My dashboard</Link> › Examinations</p>
      <h1>Which examinations are you preparing for?</h1>
      <p className="muted">Select one or more, then mark your main examination.</p>
      {categories.map((c) => (
        <section key={c.code}>
          <h2>{c.name}</h2>
          <div className="grid">
            {c.examinations.map((e) => {
              const on = selected.includes(e.code);
              return (
                <div key={e.code} className={`card choice${on ? " selected" : ""}`}>
                  <label className="check">
                    <input type="checkbox" checked={on} onChange={() => toggle(e.code)} />
                    <span>
                      <strong>{e.short_name}</strong>
                      <span className="muted"> {e.name}</span>
                    </span>
                  </label>
                  {on && (
                    <label className="check small">
                      <input type="radio" name="primary" checked={primary === e.code} onChange={() => setPrimary(e.code)} />
                      Main examination
                    </label>
                  )}
                  <p className="small" style={{ margin: "8px 0 0" }}><Link href={`/syllabus/${e.code}`}>Pattern and syllabus →</Link></p>
                </div>
              );
            })}
          </div>
        </section>
      ))}
      {error && <p className="error" role="alert">{error}</p>}
      <p className="actions">
        <button className="button" onClick={save} disabled={busy}>{busy ? "Saving…" : "Save"}</button>
        <Link href="/student">Cancel</Link>
      </p>
    </>
  );
}
