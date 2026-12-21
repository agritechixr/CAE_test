type Counts = { previous_year?: number; full_length?: number; chapter?: number };

/** A pack's chips as on the exam cards: tests open today by kind (as Mock tests counts them), and how many more
 *  the pack releases later. Used by the home cards and the Test series page so both say the same. */
export function packChips(pack: { contents?: Counts; open_contents?: Counts; coming?: number } | undefined): { chips: [number, string][]; coming: number } {
  if (!pack) return { chips: [], coming: 0 };
  const all = pack.contents ?? {};
  const c = pack.open_contents ?? all;
  const sum = (x: Counts) => (x.previous_year ?? 0) + (x.full_length ?? 0) + (x.chapter ?? 0);
  const chips = ([[c.previous_year ?? 0, "PYQ"], [c.full_length ?? 0, "Full mocks"], [c.chapter ?? 0, "Chapter"]] as [number, string][])
    .filter(([n]) => n > 0);
  return { chips, coming: pack.coming ?? Math.max(0, sum(all) - sum(c)) };
}
