/**
 * The tests of one chapter: which part of the chapter each is on, their order, and the next one to take.
 *
 * Chapter tests are named "<part>: test <n> (<exam>)", where the part is a topic of the chapter ("Terraces and
 * bunds") or its mixed test. Older tests that students have taken keep their own names and go last.
 */
const NAME = /^(.+): test (\d+)\b/;
export const EARLIER = "Earlier tests";

export const partOf = (title: string) => title.match(NAME)?.[1] ?? EARLIER;
const place = (part: string) => (part === EARLIER ? 2 : /, mixed topics$/.test(part) ? 1 : 0);

export const inOrder = (a: { title: string }, b: { title: string }) =>
  place(partOf(a.title)) - place(partOf(b.title)) || a.title.localeCompare(b.title, "en", { numeric: true });

type Mine = { attempts: number; in_progress_attempt: string | null; locked?: boolean };

/** The test to open next: one that is running, else the first not taken that is open to the student, else the first
 *  not taken. Null when every test is taken. */
export function nextOf<T>(tests: T[], mine: (t: T) => Mine | undefined): T | null {
  const fresh = tests.filter((t) => !mine(t)?.attempts);
  return tests.find((t) => mine(t)?.in_progress_attempt)
    ?? fresh.find((t) => mine(t) && !mine(t)!.locked) ?? fresh[0] ?? null;
}
