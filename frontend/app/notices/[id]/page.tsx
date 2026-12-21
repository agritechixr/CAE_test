import type { Metadata } from "next";
import Link from "next/link";
import { notFound, permanentRedirect } from "next/navigation";
import Icon from "@/components/Icon";
import { api, type PublicNotice } from "@/lib/api";
import { EXAM_LABELS, noticeDate, noticePath } from "@/lib/notices";
import { SITE_NAME, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

async function load(id: string): Promise<PublicNotice | null> {
  const n = Number.parseInt(id, 10);
  return Number.isFinite(n) && n > 0 ? api.notice(n).catch(() => null) : null;
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const n = await load((await params).id);
  if (!n) return { title: "Exam notification" };
  const exam = n.exam_code ? EXAM_LABELS[n.exam_code] ?? n.exam_code : "Exam";
  return {
    title: `${n.title.slice(0, 80)} · ${exam} notification`,
    description: `${exam}: ${n.title}${n.published_on ? ` (${noticeDate(n.published_on)})` : ""}. Official link and how to prepare.`,
    alternates: { canonical: `${SITE_URL}${noticePath(n)}` },
  };
}

/** One exam notification: what it is, the official link, and where to prepare for that exam. */
export default async function NoticePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const n = await load(id);
  if (!n) notFound();
  const path = noticePath(n);
  if (`/notices/${id}` !== path) permanentRedirect(path); // one address per notice
  const exam = n.exam_code ? EXAM_LABELS[n.exam_code] ?? n.exam_code : null;
  const others = (await api.allNotices(n.exam_code ?? undefined).catch(() => [])).filter((x) => x.id !== n.id).slice(0, 6);
  const jsonLd = {
    "@context": "https://schema.org", "@type": "NewsArticle", headline: n.title.slice(0, 110),
    ...(n.published_on ? { datePublished: n.published_on } : {}),
    mainEntityOfPage: `${SITE_URL}${path}`, publisher: { "@type": "Organization", name: SITE_NAME, url: SITE_URL },
    isBasedOn: n.url,
  };
  return (
    <>
      <p className="breadcrumb"><Link href="/notices">← All exam notifications</Link></p>
      <article className="card notice-page">
        <p className="notice-meta">
          {exam && <span className="notice-exam">{exam}</span>}
          {n.published_on && <span className="muted small">{noticeDate(n.published_on)}</span>}
        </p>
        <h1>{n.title}</h1>
        <p className="muted">This notification was published on the official website{exam ? ` of ${exam}` : ""}. Read the
          official notice for the exact dates, eligibility and fees before you apply.</p>
        <p><a className="button" href={n.url} target="_blank" rel="noopener noreferrer nofollow">
          <Icon name="file" size={16} /> Open the official notice</a></p>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      </article>
      {n.exam_code && exam && (
        <section className="card notice-prepare">
          <h2>Prepare for {exam}</h2>
          <ul className="notice-prepare-links">
            <li><Link href={`/mock-tests/${n.exam_code}`}><b>Mock tests</b><span>full-length and chapter-wise, with ranks</span></Link></li>
            <li><Link href={`/papers/${n.exam_code}`}><b>Previous-year papers</b><span>as timed tests with solutions</span></Link></li>
            <li><Link href={`/syllabus/${n.exam_code}`}><b>Syllabus</b><span>subject by subject, with the exam pattern</span></Link></li>
            <li><Link href="/daily-quiz"><b>Daily quiz</b><span>5 free questions every day</span></Link></li>
          </ul>
        </section>
      )}
      {others.length > 0 && (
        <section>
          <h2>More {exam ?? "exam"} notifications</h2>
          <ul className="card notice-list">
            {others.map((o) => (
              <li key={o.id}><Link href={noticePath(o)}>{o.title}</Link>
                {o.published_on && <span className="muted small"> · {noticeDate(o.published_on)}</span>}</li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
