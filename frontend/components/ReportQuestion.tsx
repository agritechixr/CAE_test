"use client";

import { useState } from "react";
import { ApiError } from "@/lib/auth";
import { REASON_LABEL, REPORT_STATUS_LABEL, tests, type MyReport, type ReportReason } from "@/lib/tests";

/** "Report" button for one question of an attempt: reason + comment, sent to the admins. */
export default function ReportQuestion({ attemptId, questionId, number, report, onReported }: {
  attemptId: string;
  questionId: number;
  number: number;
  report?: MyReport;
  onReported: (r: MyReport) => void;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<ReportReason>(report?.reason ?? "wrong_answer");
  const [comment, setComment] = useState(report?.comment ?? "");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /** Open the form with this question's own report, or empty when it has none yet. */
  const start = () => {
    setReason(report?.reason ?? "wrong_answer");
    setComment(report?.comment ?? "");
    setError(null);
    setOpen(true);
  };

  const send = async () => {
    if (reason === "other" && !comment.trim()) {
      setError("Please say what is wrong.");
      return;
    }
    setSending(true);
    setError(null);
    try {
      onReported(await tests.report(attemptId, questionId, { reason, comment: comment.trim() || null }));
      setOpen(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send the report. Try again.");
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      <span className="report-q">
        {report && (
          <span className={`report-state ${report.status}`} title={report.admin_reply ?? undefined}>
            ⚑ {REPORT_STATUS_LABEL[report.status]}
          </span>
        )}
        <button type="button" className="link-button small" onClick={start}>
          {report ? "Edit report" : "⚑ Report a problem"}
        </button>
      </span>
      {report?.admin_reply && <p className="report-reply small"><b>Reply:</b> {report.admin_reply}</p>}

      {open && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby={`report-${questionId}`}
          onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}>
          <div className="modal">
            <h2 id={`report-${questionId}`}>Report question {number}</h2>
            <fieldset className="report-reasons">
              <legend className="muted small">What is wrong?</legend>
              {(Object.keys(REASON_LABEL) as ReportReason[]).map((r) => (
                <label key={r}>
                  <input type="radio" name={`reason-${questionId}`} checked={reason === r} onChange={() => setReason(r)} />
                  {REASON_LABEL[r]}
                </label>
              ))}
            </fieldset>
            <label className="report-comment">
              Comment {reason === "other" ? "" : <span className="muted small">(optional)</span>}
              <textarea rows={4} maxLength={1000} value={comment} onChange={(e) => setComment(e.target.value)}
                placeholder="e.g. Option (C) should be 0.25, not 2.5; the answer should be (B) because…" />
              <span className="muted small">{comment.length}/1000</span>
            </label>
            {error && <p className="error" role="alert">{error}</p>}
            <p className="muted small">Your report goes to our team; your test answers and timer are not affected.</p>
            <div className="actions">
              <button className="button" disabled={sending} onClick={send}>{sending ? "Sending…" : "Send report"}</button>
              <button className="button secondary" disabled={sending} onClick={() => setOpen(false)}>Cancel</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
