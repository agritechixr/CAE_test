"use client";

import Link from "next/link";
import { useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { adminReports, type AdminReport } from "@/lib/reports";
import { REASON_LABEL, type ReportStatus } from "@/lib/tests";

const STATUS: Record<ReportStatus, string> = { open: "Reported", fixed: "Fixed", rejected: "No change needed" };

/** Report cards with reply / close buttons; used on the Reports page and in the question editor. */
export default function ReportList({ items, showQuestion = true, onChange }: {
  items: AdminReport[];
  showQuestion?: boolean;
  onChange: (r: AdminReport) => void;
}) {
  return (
    <div className="report-list">
      {items.map((r) => <ReportCard key={r.id} r={r} showQuestion={showQuestion} onChange={onChange} />)}
    </div>
  );
}

function ReportCard({ r, showQuestion, onChange }: { r: AdminReport; showQuestion: boolean; onChange: (r: AdminReport) => void }) {
  const [reply, setReply] = useState(r.admin_reply ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const set = async (status: ReportStatus) => {
    setBusy(true);
    setError(null);
    try {
      onChange(await adminReports.resolve(r.id, status, reply.trim() || null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={`card report-card ${r.status}`}>
      <div className="row-between">
        <b>{REASON_LABEL[r.reason]}</b>
        <span className={`report-status ${r.status}`}>{STATUS[r.status]}</span>
      </div>
      <div className="muted small">
        {r.reporter_name ?? "A student"} · {new Date(r.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}
        {r.test_title && <> · {r.test_title}{r.question_number ? `, Q.${r.question_number}` : ""}</>}
        {r.reports_on_question > 1 && <> · <b>{r.reports_on_question} reports on this question</b></>}
        {r.resolved_at && <> · Reviewed {new Date(r.resolved_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</>}
      </div>
      {r.comment ? <blockquote className="report-comment-text">{r.comment}</blockquote> : <p className="muted small">No comment.</p>}
      {showQuestion && (
        <details>
          <summary><Link href={`/admin/questions/${r.question_public_id}`}>{r.question_code}</Link> · show question</summary>
          <MathText text={r.question_stem} />
        </details>
      )}
      <label className="small">
        Reply to the student <span className="muted">(optional, they see it with the question)</span>
        <textarea rows={2} maxLength={1000} value={reply} onChange={(e) => setReply(e.target.value)} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions">
        {showQuestion && <Link className="button small" href={`/admin/questions/${r.question_public_id}`}>Edit the question</Link>}
        {r.status !== "rejected" && <button className="button small secondary" disabled={busy} onClick={() => set("rejected")}>No change needed</button>}
        {r.status !== "fixed" && <button className="button small secondary" disabled={busy} onClick={() => set("fixed")}>Mark fixed</button>}
        {r.status !== "open" && <button className="button small secondary" disabled={busy} onClick={() => set("open")}>Reopen</button>}
      </div>
    </div>
  );
}
