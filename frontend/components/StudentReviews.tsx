// Home page: reviews written by students and approved by an admin. Hidden until there is at least one real review.
import type { PublicReview } from "@/lib/insights";
import { EXAM_LABELS } from "@/lib/notices";

export default function StudentReviews({ items }: { items: PublicReview[] }) {
  if (items.length === 0) return null;
  return (
    <section className="home-section" aria-labelledby="reviews-title">
      <h2 id="reviews-title">What students say</h2>
      <div className="reviews">
        {items.map((r, i) => (
          <figure className="card review-card" key={i}>
            <span className="stars" aria-label={`${r.rating} of 5 stars`}>{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</span>
            <blockquote>{r.text}</blockquote>
            <figcaption className="muted small">
              <b>{r.name}</b>{r.exam_code ? ` · ${EXAM_LABELS[r.exam_code] ?? r.exam_code}` : ""} · {r.tests_taken} test{r.tests_taken === 1 ? "" : "s"} taken
            </figcaption>
          </figure>
        ))}
      </div>
      <p className="muted small">Written by students who have taken tests here, shown as written after a check for spam.</p>
    </section>
  );
}
