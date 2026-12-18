/** Grey placeholder blocks shown while a page loads, in the shape of what is coming. */
export default function Skeleton({ count = 4, kind = "tile" }: { count?: number; kind?: "tile" | "row" }) {
  return (
    <div className={kind === "tile" ? "hub" : "skeleton-rows"} aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }, (_, i) => <div key={i} className={`skeleton ${kind}`} />)}
    </div>
  );
}
