"use client";

import { useCallback, useEffect, useState } from "react";
import ReportList from "@/components/ReportList";
import { ApiError } from "@/lib/auth";
import { adminReports, type AdminReport, type ApplyResult } from "@/lib/reports";

/** In the question editor: students' reports on this question, and pushing the fix into published tests. */
export default function QuestionReports({ publicId, published }: { publicId: string; published: boolean }) {
  const [items, setItems] = useState<AdminReport[] | null>(null);
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ApplyResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => { adminReports.forQuestion(publicId).then(setItems).catch(() => setItems([])); }, [publicId]);
  useEffect(load, [load]);

  const apply = async () => {
    setBusy(true);
    setError(null);
    try {
      setResult(await adminReports.applyToTests(publicId, reply.trim() || null));
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not apply the fix.");
    } finally {
      setBusy(false);
    }
  };

  const waiting = items?.filter((r) => r.status === "open") ?? [], reviewed = items?.filter((r) => r.status !== "open") ?? [];
  const open = waiting.length;
  return (
    <section className="card question-reports">
      <h2>Student reports {items ? `(${open} waiting)` : ""}</h2>
      {open > 0 && <ReportList items={waiting} showQuestion={false} onChange={load} />}
      {reviewed.length > 0 && (
        <details>
          <summary>Reviewed ({reviewed.length})</summary>
          <ReportList items={reviewed} showQuestion={false} onChange={load} />
        </details>
      )}
      {items && items.length === 0 && <p className="muted small">No student has reported this question.</p>}
      <h3 className="small">Apply fix to published tests</h3>
      <p className="muted small">
        Published tests keep the copy of this question they were published with. After correcting and publishing the
        question, copy it into those tests: finished attempts are marked again{open ? " and its reports move to Reviewed as fixed" : ""}.
        Not done for a test if the question type or the number of options changed.
      </p>
      {open > 0 && (
        <label className="small">Reply to the students who reported it (optional)
          <textarea rows={2} maxLength={1000} value={reply} onChange={(e) => setReply(e.target.value)}
            placeholder="Thanks, the answer has been corrected to (B)." />
        </label>
      )}
      <button className="button secondary" disabled={busy || !published} onClick={apply}
        title={published ? undefined : "Publish the corrected question first"}>
        {busy ? "Applying…" : "Apply fix to published tests"}
      </button>
      {!published && <span className="muted small"> Publish the question first.</span>}
      {error && <p className="error" role="alert">{error}</p>}
      {result && (
        <p className="hint" role="status">
          {result.tests_updated.length ? `Updated ${result.tests_updated.length} test(s): ${result.tests_updated.join(", ")}. ` : "No test needed a change. "}
          {result.attempts_remarked > 0 && `${result.attempts_remarked} attempt(s) re-marked. `}
          {result.reports_closed > 0 && `${result.reports_closed} report(s) closed. `}
          {result.tests_skipped.length > 0 && `Not changed (type or options changed, fix by hand): ${result.tests_skipped.join(", ")}.`}
        </p>
      )}
    </section>
  );
}
