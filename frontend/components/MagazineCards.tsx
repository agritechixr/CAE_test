import Link from "next/link";
import { issueDate, issuePath, KIND_NAME, KINDS, type Issues, type Kind } from "@/lib/magazine";

const WAITING: Record<Kind, string> = {
  daily: "Comes when today's news is confirmed", weekly: "Out every Monday", monthly: "Out on the 1st of every month",
};

/** Links to the newest daily, weekly and monthly issue. */
export default function MagazineCards({ issues }: { issues: Issues }) {
  return (
    <div className="mag-cards">
      {KINDS.map((k) => {
        const i = issues[k][0];
        const text = <><b>{KIND_NAME[k]}</b><span className="muted small">{i ? `${issueDate(k, i)} · ${i.count} news` : WAITING[k]}</span></>;
        return i ? <Link key={k} href={issuePath(k)} className="card lift">{text}<span className="mag-read">Read →</span></Link>
          : <div key={k} className="card">{text}</div>;
      })}
    </div>
  );
}
