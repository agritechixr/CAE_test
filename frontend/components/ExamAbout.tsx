import { aboutDate, applyState, examAbout } from "@/lib/examabout";

/** "About this exam": seats, degree and the last date at a glance; age, dates and official links when opened. */
export default function ExamAbout({ code }: { code: string }) {
  const a = examAbout(code);
  if (!a) return null;
  const state = applyState(a);
  const site = <a href={a.site.url} target="_blank" rel="noopener noreferrer">{a.site.name} ↗</a>;
  if (!a.rows) return <p className="muted small" id="about">Seats, eligibility and new notices: see the official website, {site}</p>;
  return (
    <section className="card exam-about" id="about">
      <h2>About this exam</h2>
      <div className="pills">
        {a.glance?.map((g) => <span key={g} className="pill">{g}</span>)}
        {state && <span className={`pill${state.open ? " ok" : ""}`}>{state.text}</span>}
      </div>
      <details>
        <summary>Who can apply, seats, age and dates</summary>
        <dl>
          {a.rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
        </dl>
        {a.unchecked && <p className="notice">{a.unchecked}</p>}
        <p className="muted small">
          {a.checked ? `Read from the official notice on ${aboutDate(a.checked)}. ` : ""}Dates and seats can change: always check the official website before you apply.
        </p>
      </details>
      <p className="exam-about-links">
        <span>Official website for updates: {site}</span>
        {a.notice && <a href={a.notice.url} target="_blank" rel="noopener noreferrer">{a.notice.label} ↗</a>}
      </p>
    </section>
  );
}
