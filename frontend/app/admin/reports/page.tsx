"use client";

import { useCallback, useEffect, useState } from "react";
import ReportList from "@/components/ReportList";
import { ApiError } from "@/lib/auth";
import { adminReports, type ReportPage } from "@/lib/reports";
import { REASON_LABEL, type ReportReason, type ReportStatus } from "@/lib/tests";

const TABS: { status: ReportStatus | ""; label: string }[] = [
  { status: "open", label: "Open" }, { status: "fixed", label: "Fixed" },
  { status: "rejected", label: "No change needed" }, { status: "", label: "All" },
];

export default function ReportsPage() {
  const [status, setStatus] = useState<ReportStatus | "">("open");
  const [reason, setReason] = useState<ReportReason | "">("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<ReportPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    adminReports.list({ status, reason, page }).then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the reports."));
  }, [status, reason, page]);
  useEffect(load, [load]);

  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <>
      <h1>Question reports</h1>
      <p className="muted">
        Students report questions that are unclear or have a wrong option or answer. Fix the question in the editor,
        publish it, then use <b>Apply fix to published tests</b> there: students&apos; copies are updated, their attempts
        re-marked and the open reports closed.
      </p>
      <div className="filters">
        {TABS.map((t) => (
          <button key={t.label} type="button" className={`chip${status === t.status ? " active" : ""}`}
            onClick={() => { setStatus(t.status); setPage(1); }}>
            {t.label}{t.status && data ? <span className="chip-count">{data.counts[t.status]}</span> : null}
          </button>
        ))}
        <select value={reason} onChange={(e) => { setReason(e.target.value as ReportReason | ""); setPage(1); }} aria-label="Reason">
          <option value="">Any reason</option>
          {(Object.keys(REASON_LABEL) as ReportReason[]).map((r) => <option key={r} value={r}>{REASON_LABEL[r]}</option>)}
        </select>
      </div>
      {error && <p className="error">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? (
        <p className="muted">No reports here.</p>
      ) : (
        <>
          <ReportList items={data.items} onChange={() => load()} />
          {pages > 1 && (
            <div className="actions">
              <button className="button secondary small" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <span className="muted small">Page {page} of {pages}</span>
              <button className="button secondary small" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
            </div>
          )}
        </>
      )}
    </>
  );
}
