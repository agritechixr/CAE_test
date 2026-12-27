/**
 * Chapter-wise tests sorted into broad areas, the same way for every exam:
 * core Agricultural Engineering (farm machinery, irrigation, soil and water conservation, renewable energy,
 * processing, basic engineering and science) and General Studies (science, polity, geography, history, ...).
 *
 * Tests only carry a subject and a topic name, so the area is found from those names. A test that matches
 * nothing stays visible under "Other chapters" of its side (core or GS).
 */

import { partOf } from "@/lib/chapters";

export type Area = { key: string; label: string; gs: boolean };

export const CORE_AREAS: Area[] = [
  { key: "fm", label: "Farm machinery and power", gs: false },
  { key: "id", label: "Irrigation and drainage", gs: false },
  { key: "swc", label: "Soil and water conservation and watershed management", gs: false },
  { key: "re", label: "Renewable energy and electrification", gs: false },
  { key: "pfe", label: "Food processing and dairy engineering", gs: false },
  { key: "basic", label: "Basic engineering and science (workshop, agronomy, soil science, surveying)", gs: false },
  { key: "core-other", label: "Other chapters", gs: false },
];

export const GS_AREAS: Area[] = [
  { key: "sci", label: "Science (physics, chemistry, biology)", gs: true },
  { key: "polity", label: "Polity and economy", gs: true },
  { key: "geo", label: "Geography", gs: true },
  { key: "hist", label: "History and culture", gs: true },
  { key: "ca", label: "Current affairs", gs: true },
  { key: "state", label: "State GK", gs: true },
  { key: "math", label: "Maths, reasoning and aptitude", gs: true },
  { key: "hindi", label: "Hindi", gs: true },
  { key: "eng", label: "English", gs: true },
  { key: "gs-mixed", label: "Mixed GS practice", gs: true },
];

const ALL = [...CORE_AREAS, ...GS_AREAS];
export const areaByKey = (key: string) => ALL.find((a) => a.key === key)!;

/** Subjects that belong to General Studies / language / aptitude rather than core engineering. */
const GS_SUBJECT = /^(general (awareness|knowledge|studies|hindi|aptitude)|english|reasoning|data analysis)/i;

const GS_RULES: [RegExp, string][] = [
  [/hindi|हिन्दी/i, "hindi"],
  [/english|verbal/i, "eng"],
  [/current|सामयिक/i, "ca"],
  [/bihar|rajasthan gk|uttar pradesh gk/i, "state"],
  [/science/i, "sci"],
  [/polity|economy|government/i, "polity"],
  [/geograph/i, "geo"],
  [/histor/i, "hist"],
  [/math|quantitative|reasoning|analytical|aptitude|data analysis/i, "math"],
];

// Order matters: the first match wins, so specific names come before broad ones.
const CORE_RULES: [RegExp, string][] = [
  [/renewable|green energy|electrif|electric motor|power distribution/i, "re"],
  [/surveying|levell/i, "basic"],
  [/drainage|irrigation|groundwater|wells/i, "id"],
  [/conservation|watershed|hydrolog|land development|water resources|dryland|soil and water/i, "swc"],
  [/process|dairy|food|grain|storage|warehous|biology|biotech/i, "pfe"],
  [/farm (power|machinery)|tractor/i, "fm"],
  [/surveying|levell|fluid|strength|mechanics|thermodynamic|machine|mathematics|measurement|instrument|robotic|housing|structure|workshop|general agriculture|agronomy|soil science|engineering materials|strength of materials/i, "basic"],
];

/** The broad area of a chapter-wise test. */
export function areaOf(t: { subject?: string | null; topic?: string | null; title: string }): Area {
  const subject = t.subject ?? "";
  const gs = GS_SUBJECT.test(subject);
  const rules = gs ? GS_RULES : CORE_RULES;
  // The topic is the most precise; the subject decides when a test has no topic.
  for (const text of [t.topic, subject]) {
    if (!text) continue;
    for (const [re, key] of rules) if (re.test(text)) return areaByKey(key);
  }
  if (gs) {
    if (/hindi/i.test(subject)) return areaByKey("hindi");
    if (/english/i.test(subject)) return areaByKey("eng");
    return areaByKey("gs-mixed");
  }
  return areaByKey("core-other");
}

/** Group tests by area, in the fixed area order, leaving out empty areas. */
export function byArea<T extends { subject?: string | null; topic?: string | null; title: string }>(tests: T[]) {
  const map = new Map<string, T[]>();
  for (const t of tests) {
    const a = areaOf(t);
    map.set(a.key, [...(map.get(a.key) ?? []), t]);
  }
  return ALL.filter((a) => map.has(a.key)).map((a) => ({ area: a, tests: map.get(a.key)! }));
}

/** Within an area: a broad subject (a whole paper) is split by topic, a narrow one stays together. */
export function chapterOf(t: { subject?: string | null; topic?: string | null; title: string; paper?: string | null }): string {
  if (t.paper) return partOf(t.title); // another subject's test (ICAR PG Horticulture, …)
  const s = t.subject ?? "";
  const broad = /paper [12]|workshop staff|professional knowledge|engineering aptitude|general (awareness|knowledge|studies|hindi)/i.test(s);
  return (broad && t.topic) || s || t.topic || "Other";
}
