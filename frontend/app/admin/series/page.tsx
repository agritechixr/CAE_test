"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ApiError } from "@/lib/auth";
import { catalog, type ExamAdmin } from "@/lib/questions";
import { adminSeries, rupees, type AdminSeries, type SeriesIn } from "@/lib/series";
import { adminTests, KIND_LABEL, type AdminTestSummary } from "@/lib/tests";

type Draft = Omit<SeriesIn, "price_rupees" | "validity_days"> & { price_rupees: string; validity_days: string };

const EMPTY: Draft = { title: "", exam_code: "", description: "", price_rupees: "499", validity_days: "180",
                       is_free: false, is_active: true, items: [] };

const toLocal = (iso: string | null) => (iso ? new Date(iso).toISOString().slice(0, 16) : "");

/** Test series: packages of mock tests with a price and how long access lasts. */
export default function AdminSeriesPage() {
  const [list, setList] = useState<AdminSeries[] | null>(null);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [tests, setTests] = useState<AdminTestSummary[]>([]);
  const [editing, setEditing] = useState<number | "new" | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);

  const load = () => adminSeries.list().then(setList).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load."));
  useEffect(() => {
    load();
    catalog.exams().then(setExams).catch(() => {});
    adminTests.list({}).then(setTests).catch(() => {});
  }, []);

  const examTests = useMemo(() => tests.filter((t) => t.exam_code === draft.exam_code && t.status !== "archived"), [tests, draft.exam_code]);
  const chosen = new Set(draft.items.map((i) => i.test_id));

  function edit(s: AdminSeries | null) {
    setError(null);
    setWarnings([]);
    if (!s) {
      setEditing("new");
      setDraft({ ...EMPTY, exam_code: exams[0]?.code ?? "" });
      return;
    }
    setEditing(s.id);
    setDraft({ title: s.title, exam_code: s.exam_code, description: s.description ?? "", price_rupees: String(s.price_paise / 100),
               validity_days: String(s.validity_days), is_free: s.is_free, is_active: s.is_active,
               items: s.items.map((i) => ({ test_id: i.test_id, available_from: i.available_from })) });
  }

  function toggle(testId: number) {
    setDraft((d) => ({ ...d, items: chosen.has(testId) ? d.items.filter((i) => i.test_id !== testId)
                                                        : [...d.items, { test_id: testId, available_from: null }] }));
  }

  function move(index: number, by: number) {
    setDraft((d) => {
      const items = [...d.items];
      const j = index + by;
      if (j < 0 || j >= items.length) return d;
      [items[index], items[j]] = [items[j], items[index]];
      return { ...d, items };
    });
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body: SeriesIn = { ...draft, description: draft.description || null, price_rupees: draft.is_free ? 0 : Number(draft.price_rupees),
                             validity_days: Number(draft.validity_days) };
    try {
      const saved = editing === "new" ? await adminSeries.create(body) : await adminSeries.update(editing as number, body);
      if (saved.warnings.length) {
        edit(saved);  // keep it open so the warnings are seen
        setWarnings(saved.warnings);
      } else {
        setEditing(null);
      }
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(s: AdminSeries) {
    if (!confirm(`Delete “${s.title}”? This cannot be undone.`)) return;
    try {
      await adminSeries.remove(s.id);
      setEditing(null);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete.");
    }
  }

  const titleOf = (id: number) => tests.find((t) => t.id === id);

  return (
    <>
      <div className="row-between">
        <h1>Test series</h1>
        <button className="button" onClick={() => edit(null)}>New test series</button>
      </div>
      <p className="muted">
        A test series is what students buy: a set of mock tests for one examination, a price and how many days access lasts.
        Tests marked <b>free</b> (in Tests) are free for logged-in students (one per section for each exam; listed on the Free tests page). Discount codes and sales are under <Link href="/admin/sales">Sales</Link>.
      </p>
      {error && <p className="error" role="alert">{error}</p>}

      {editing !== null && (
        <form className="card form" onSubmit={save}>
          <h2>{editing === "new" ? "New test series" : "Edit test series"}</h2>
          {warnings.map((w) => <div className="notice" key={w}>{w}</div>)}
          <label>Title<input required minLength={3} maxLength={300} value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} /></label>
          <label>Examination
            <select value={draft.exam_code} onChange={(e) => setDraft({ ...draft, exam_code: e.target.value, items: [] })}>
              {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
            </select>
          </label>
          <label>Description (shown to students; Markdown allowed)
            <textarea rows={4} maxLength={5000} value={draft.description ?? ""} onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
          </label>
          <div className="grid two tight">
            <label>Price (₹)
              <input type="number" min={draft.is_free ? 0 : 1} step="1" max={100000} disabled={draft.is_free} required
                     value={draft.is_free ? "0" : draft.price_rupees} onChange={(e) => setDraft({ ...draft, price_rupees: e.target.value })} />
            </label>
            <label>Access for (days)
              <input type="number" min={1} max={1095} required value={draft.validity_days} onChange={(e) => setDraft({ ...draft, validity_days: e.target.value })} />
            </label>
          </div>
          <label className="check"><input type="checkbox" checked={draft.is_free} onChange={(e) => setDraft({ ...draft, is_free: e.target.checked })} /> Free series (students enrol without paying)</label>
          <label className="check"><input type="checkbox" checked={draft.is_active} onChange={(e) => setDraft({ ...draft, is_active: e.target.checked })} /> On sale (shown in the catalogue)</label>

          <h3>Tests in this series ({draft.items.length})</h3>
          {draft.items.length > 0 && (
            <ol className="series-items">
              {draft.items.map((item, i) => {
                const t = titleOf(item.test_id);
                return (
                  <li key={item.test_id}>
                    <span>{t?.title ?? `Test ${item.test_id}`} {t && <span className={`badge ${t.status}`}>{t.status}</span>} {t?.is_free && <span className="badge free">Free</span>}</span>
                    <span className="actions small">
                      <label className="inline">Opens
                        <input type="datetime-local" value={toLocal(item.available_from)}
                               onChange={(e) => setDraft({ ...draft, items: draft.items.map((x) => x.test_id === item.test_id
                                 ? { ...x, available_from: e.target.value ? new Date(e.target.value).toISOString() : null } : x) })} />
                      </label>
                      <button type="button" className="link" onClick={() => move(i, -1)} aria-label="Move up">↑</button>
                      <button type="button" className="link" onClick={() => move(i, 1)} aria-label="Move down">↓</button>
                      <button type="button" className="link" onClick={() => toggle(item.test_id)}>Remove</button>
                    </span>
                  </li>
                );
              })}
            </ol>
          )}
          <details>
            <summary>Add tests for this examination ({examTests.filter((t) => !chosen.has(t.id)).length} available)</summary>
            {examTests.length === 0 ? <p className="muted">No tests for this examination yet. Build them under <Link href="/admin/tests">Tests</Link>.</p> : (
              <div className="check-list column">
                {examTests.filter((t) => !chosen.has(t.id)).map((t) => (
                  <label key={t.id} className="check">
                    <input type="checkbox" checked={false} onChange={() => toggle(t.id)} />
                    {t.title} <span className="muted small">· {KIND_LABEL[t.kind]} · {t.question_count} Q · {t.status}{t.is_free ? " · free" : ""}</span>
                  </label>
                ))}
              </div>
            )}
          </details>
          <p className="actions">
            <button className="button" disabled={busy}>{busy ? "Saving…" : "Save"}</button>
            <button type="button" className="link" onClick={() => setEditing(null)}>Close</button>
          </p>
        </form>
      )}

      {!list ? <p className="muted">Loading…</p> : list.length === 0 ? (
        <div className="card"><p className="muted">No test series yet. Create one to start selling mock tests.</p></div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Series</th><th>Price</th><th>Validity</th><th>Tests</th><th>Students with access</th><th>Sold</th><th>Revenue</th><th></th></tr></thead>
            <tbody>
              {list.map((s) => (
                <tr key={s.id}>
                  <td>
                    <b>{s.title}</b> {!s.is_active && <span className="badge archived">Hidden</span>}
                    <div className="muted small">{s.exam_name} · <Link href={`/series/${s.slug}`}>student view</Link></div>
                  </td>
                  <td>{s.is_free ? "Free" : rupees(s.price_paise)}</td>
                  <td>{s.validity_days} days</td>
                  <td>{s.items.length}</td>
                  <td>{s.students_with_access}</td>
                  <td>{s.paid_orders}</td>
                  <td>{rupees(s.revenue_paise)}</td>
                  <td className="actions">
                    <button className="link" onClick={() => edit(s)}>Edit</button>
                    {s.paid_orders === 0 && <button className="link danger-text" onClick={() => remove(s)}>Delete</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
