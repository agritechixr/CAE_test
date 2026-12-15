"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import { catalog, type ExamAdmin, type SubjectAdmin, type TopicNode } from "@/lib/questions";

function message(err: unknown) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// ---------------- examinations ----------------

function ExamRow({ exam, subjects, onSaved }: { exam: ExamAdmin; subjects: SubjectAdmin[]; onSaved: (e: ExamAdmin) => void }) {
  const [editing, setEditing] = useState<"details" | "subjects" | null>(null);
  const [details, setDetails] = useState({ name: exam.name, short_name: exam.short_name, description: exam.description ?? "" });
  const [links, setLinks] = useState(exam.subjects.map(({ subject_code, is_general }) => ({ subject_code, is_general })));
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<ExamAdmin>) {
    setError(null);
    try {
      onSaved(await action());
      setEditing(null);
    } catch (err) {
      setError(message(err));
    }
  }

  const linked = (code: string) => links.find((l) => l.subject_code === code);

  return (
    <tr>
      <td><code>{exam.code}</code></td>
      <td>
        <b>{exam.short_name}</b> <span className="muted">{exam.name}</span>
        {editing === "details" && (
          <form className="form" onSubmit={(e) => { e.preventDefault(); run(() => catalog.updateExam(exam.code, details)); }}>
            <label>Name<input required value={details.name} onChange={(e) => setDetails({ ...details, name: e.target.value })} /></label>
            <label>Short name<input required value={details.short_name} onChange={(e) => setDetails({ ...details, short_name: e.target.value })} /></label>
            <label>Description<input value={details.description} onChange={(e) => setDetails({ ...details, description: e.target.value })} /></label>
            <div className="actions"><button className="button small">Save</button><button type="button" className="link" onClick={() => setEditing(null)}>Cancel</button></div>
          </form>
        )}
        {editing === "subjects" && (
          <form className="form" onSubmit={(e) => { e.preventDefault(); run(() => catalog.setExamSubjects(exam.code, links)); }}>
            <p className="hint">Tick the subjects in this exam's syllabus. "General" ones (Hindi, GS) are listed last.</p>
            <div className="table-wrap">
              <table>
                <tbody>
                  {subjects.map((s) => (
                    <tr key={s.code}>
                      <td>
                        <label className="check">
                          <input type="checkbox" checked={!!linked(s.code)} onChange={(e) => setLinks(e.target.checked
                            ? [...links, { subject_code: s.code, is_general: false }]
                            : links.filter((l) => l.subject_code !== s.code))} />
                          {s.name}
                        </label>
                      </td>
                      <td>
                        {linked(s.code) && (
                          <label className="check small">
                            <input type="checkbox" checked={linked(s.code)!.is_general} onChange={(e) => setLinks(links.map((l) =>
                              l.subject_code === s.code ? { ...l, is_general: e.target.checked } : l))} />
                            General
                          </label>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="actions"><button className="button small">Save subjects</button><button type="button" className="link" onClick={() => setEditing(null)}>Cancel</button></div>
          </form>
        )}
        {error && <p className="error" role="alert">{error}</p>}
      </td>
      <td>{exam.category_code ?? "—"}</td>
      <td>{exam.subjects.length}</td>
      <td>{exam.question_count}</td>
      <td>{exam.is_active ? "Active" : <span className="muted">Hidden</span>}{exam.admin_edited && <div className="count">edited here</div>}</td>
      <td className="actions">
        <button className="link" onClick={() => setEditing(editing === "details" ? null : "details")}>Edit</button>
        <button className="link" onClick={() => setEditing(editing === "subjects" ? null : "subjects")}>Subjects</button>
        <button className="link" onClick={() => {
          if (exam.is_active && !window.confirm(`Hide ${exam.short_name} from students?`)) return;
          run(() => catalog.updateExam(exam.code, { is_active: !exam.is_active }));
        }}>{exam.is_active ? "Hide" : "Show"}</button>
      </td>
    </tr>
  );
}

function NewExamForm({ onCreated }: { onCreated: (e: ExamAdmin) => void }) {
  const blank = { code: "", name: "", short_name: "", category_code: "STATE_AE", conducting_body: "", description: "" };
  const [form, setForm] = useState(blank);
  const [error, setError] = useState<string | null>(null);
  return (
    <details>
      <summary>Add an examination</summary>
      <form className="form" onSubmit={async (e) => {
        e.preventDefault();
        setError(null);
        try { onCreated(await catalog.createExam(form)); setForm(blank); } catch (err) { setError(message(err)); }
      }}>
        <label>Code<input required pattern="[A-Za-z][A-Za-z0-9_]{1,39}" placeholder="e.g. MPSC_AE" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} /></label>
        <label>Name<input required minLength={3} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
        <label>Short name<input required minLength={2} value={form.short_name} onChange={(e) => setForm({ ...form, short_name: e.target.value })} /></label>
        <label>Group
          <select value={form.category_code} onChange={(e) => setForm({ ...form, category_code: e.target.value })}>
            <option value="STATE_AE">State AE</option><option value="GENERAL">General</option>
          </select>
        </label>
        <label>Conducting body<input value={form.conducting_body} onChange={(e) => setForm({ ...form, conducting_body: e.target.value })} /></label>
        <label>Description<input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
        {error && <p className="error" role="alert">{error}</p>}
        <div><button className="button small">Add examination</button></div>
      </form>
    </details>
  );
}

// ---------------- subjects and topics ----------------

function TopicItem({ node, subject, depth, onChanged, setError }: {
  node: TopicNode; subject: SubjectAdmin; depth: number; onChanged: (s: SubjectAdmin) => void; setError: (m: string | null) => void;
}) {
  async function run(action: () => Promise<SubjectAdmin>) {
    setError(null);
    try { onChanged(await action()); } catch (err) { setError(message(err)); }
  }
  return (
    <li>
      <div className="node">
        <span>{node.name}</span>
        <span className="count">{node.question_count} questions · <code>{node.code}</code></span>
        <button className="link" onClick={() => {
          const name = window.prompt("New name:", node.name);
          if (name && name.trim() !== node.name) run(() => catalog.renameTopic(node.id, name));
        }}>Rename</button>
        {depth === 0 && (
          <button className="link" onClick={() => {
            const name = window.prompt(`New subtopic under "${node.name}":`);
            if (name) run(() => catalog.addTopic(subject.code, name, node.id));
          }}>Add subtopic</button>
        )}
        <button className="link" onClick={() => {
          if (window.confirm(`Delete "${node.name}"?`)) run(() => catalog.deleteTopic(node.id));
        }}>Delete</button>
      </div>
      {node.subtopics.length > 0 && (
        <ul>{node.subtopics.map((s) => <TopicItem key={s.id} node={s} subject={subject} depth={depth + 1} onChanged={onChanged} setError={setError} />)}</ul>
      )}
    </li>
  );
}

function SubjectPanel({ subject, onChanged }: { subject: SubjectAdmin; onChanged: (s: SubjectAdmin) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [newTopic, setNewTopic] = useState("");
  return (
    <div className="card">
      <div className="row">
        <div>
          <h3>{subject.name}</h3>
          <span className="count"><code>{subject.code}</code> · {subject.question_count} questions</span>
        </div>
        <button className="link" onClick={async () => {
          const name = window.prompt("Subject name:", subject.name);
          if (!name || name === subject.name) return;
          try { onChanged(await catalog.updateSubject(subject.code, { name })); } catch (err) { setError(message(err)); }
        }}>Rename subject</button>
      </div>
      {subject.description && <p className="subject-note">{subject.description}</p>}
      {subject.topics.length === 0 ? <p className="muted">No topics yet.</p> : (
        <ul className="tree">
          {subject.topics.map((t) => <TopicItem key={t.id} node={t} subject={subject} depth={0} onChanged={onChanged} setError={setError} />)}
        </ul>
      )}
      <form className="actions" onSubmit={async (e) => {
        e.preventDefault();
        setError(null);
        try { onChanged(await catalog.addTopic(subject.code, newTopic, null)); setNewTopic(""); } catch (err) { setError(message(err)); }
      }}>
        <input className="search-input" required minLength={2} placeholder="New topic" value={newTopic} onChange={(e) => setNewTopic(e.target.value)} />
        <button className="button small">Add topic</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}

function NewSubjectForm({ onCreated }: { onCreated: (s: SubjectAdmin) => void }) {
  const [form, setForm] = useState({ code: "", name: "", description: "" });
  const [error, setError] = useState<string | null>(null);
  return (
    <details>
      <summary>Add a subject</summary>
      <form className="form" onSubmit={async (e) => {
        e.preventDefault();
        setError(null);
        try { onCreated(await catalog.createSubject(form)); setForm({ code: "", name: "", description: "" }); } catch (err) { setError(message(err)); }
      }}>
        <label>Code<input required pattern="[A-Za-z][A-Za-z0-9_]{1,39}" placeholder="e.g. MP_GS" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} /></label>
        <label>Name<input required minLength={2} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
        <label>Description (optional)<input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
        {error && <p className="error" role="alert">{error}</p>}
        <div><button className="button small">Add subject</button></div>
      </form>
    </details>
  );
}

export default function CatalogPage() {
  const [exams, setExams] = useState<ExamAdmin[] | null>(null);
  const [subjects, setSubjects] = useState<SubjectAdmin[] | null>(null);
  const [selected, setSelected] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    catalog.exams().then(setExams).catch((err) => setError(message(err)));
    catalog.subjects().then((s) => { setSubjects(s); setSelected(s[0]?.code ?? ""); }).catch((err) => setError(message(err)));
  }, []);

  const replaceExam = (e: ExamAdmin) => setExams((list) => list && (list.some((x) => x.code === e.code) ? list.map((x) => (x.code === e.code ? e : x)) : [...list, e]));
  const replaceSubject = (s: SubjectAdmin) => setSubjects((list) => list && (list.some((x) => x.code === s.code) ? list.map((x) => (x.code === s.code ? s : x)) : [...list, s]));

  if (error) return <p className="error">{error}</p>;
  if (!exams || !subjects) return <p className="muted">Loading…</p>;
  const subject = subjects.find((s) => s.code === selected);

  return (
    <>
      <h1>Catalogue</h1>
      <p className="muted">Changes here are kept when the seed data is loaded again.</p>

      <h2>Examinations</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Code</th><th>Examination</th><th>Group</th><th>Subjects</th><th>Questions</th><th>Status</th><th></th></tr></thead>
          <tbody>{exams.map((e) => <ExamRow key={e.code} exam={e} subjects={subjects} onSaved={replaceExam} />)}</tbody>
        </table>
      </div>
      <NewExamForm onCreated={replaceExam} />

      <h2>Subjects and topics</h2>
      <div className="filters">
        <select value={selected} onChange={(e) => setSelected(e.target.value)} aria-label="Subject">
          {subjects.map((s) => <option key={s.code} value={s.code}>{s.name} ({s.question_count})</option>)}
        </select>
      </div>
      {subject && <SubjectPanel key={subject.code} subject={subject} onChanged={replaceSubject} />}
      <NewSubjectForm onCreated={(s) => { replaceSubject(s); setSelected(s.code); }} />
    </>
  );
}
