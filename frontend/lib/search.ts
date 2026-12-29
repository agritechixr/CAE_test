/**
 * Site search ("go to"): every page, each exam's sections, syllabus subjects (with their topics), chapter-test areas,
 * previous-year papers, full mocks and packs. Words students actually type are mapped by ALIASES ("pyq", "old paper",
 * "fees", "bihar", "swce", "हिंदी" ...), so a short query lands on the right page.
 */

export type SearchItem = {
  /** Title shown in the list. */
  t: string;
  /** Second line (where it is). */
  s?: string;
  /** Link. */
  h: string;
  /** Extra words it can be found by (not shown). */
  k?: string;
  /** Group label in the list. */
  g: string;
  /** Higher comes first when scores tie. */
  p?: number;
};

/** Words for each exam, so "bihar", "aieea" or "t3" find it. */
export const EXAM_WORDS: Record<string, string> = {
  GATE_AG: "gate ag agricultural engineering iit",
  ICAR_PG: "icar pg aieea jrf icar-pg masters admission nta",
  ICAR_T3_T4: "icar icarta ta t3 t4 technical assistant senior technical asrb technician field farm laboratory lab agriculture agri workshop staff engineering ae animal science fisheries home community",
  BPSC_AE: "bpsc bihar assistant engineer ae",
  RPSC_AE: "rpsc rajasthan aae assistant agriculture engineer",
  UPPSC_AE: "uppsc up uttar pradesh assistant engineer ae",
  UPSSSC_JE_AG: "upsssc up uttar pradesh junior engineer je agriculture",
  MPESB_G3_AE: "mpesb mp vyapam peb madhya pradesh group 3 sub engineer agricultural engineering paper j",
  NSC_DT_AE: "nsc nscl national seeds corporation diploma trainee agricultural engineering",
  OICL_AO_AG: "oicl oriental insurance company limited administrative officer ao agriculture specialist officer",
  CWC_MT_TECH: "cwc central water commission am assistant manager technical",
};

/** Typed word -> words that appear in the items. A query word matches if it, or one of these, starts a word. */
const ALIASES: Record<string, string[]> = {
  pyq: ["previous", "papers", "pyq"], pyqs: ["previous", "papers"], old: ["previous"], past: ["previous"],
  paper: ["papers", "previous"], question: ["papers", "previous", "saved"], solved: ["previous", "papers"],
  mock: ["mock", "full"], mocks: ["mock", "full"], test: ["tests", "mock"], exam: ["exams", "tests"],
  practice: ["chapter", "mock", "quiz"], grand: ["full"], fulllength: ["full"], full: ["full"],
  chapter: ["chapter"], chapterwise: ["chapter"], topic: ["chapter", "topics", "syllabus"], topicwise: ["chapter"],
  unit: ["chapter", "syllabus"], subject: ["syllabus", "chapter"],
  price: ["pack", "price"], prices: ["pack"], fee: ["pack", "price"], fees: ["pack", "price"], buy: ["pack", "series"],
  pay: ["pack", "purchases"], payment: ["pack", "purchases"], cost: ["pack"], subscribe: ["pack", "series"],
  subscription: ["pack", "series"], purchase: ["pack", "purchases"], plan: ["pack", "guide"], package: ["pack"],
  offer: ["pack", "series"], discount: ["pack", "series"], coupon: ["pack", "series"], course: ["pack", "series"],
  quiz: ["quiz"], daily: ["quiz"], today: ["quiz"],
  login: ["login"], signin: ["login"], logout: ["login"], register: ["sign"], signup: ["sign"], join: ["sign"],
  account: ["sign", "profile", "dashboard"],
  dashboard: ["dashboard"], result: ["results", "dashboard", "performance", "notifications"],
  results: ["results", "dashboard", "performance"], score: ["performance", "dashboard"], rank: ["performance", "dashboard"],
  report: ["performance", "sample"], analysis: ["performance", "sample"], progress: ["performance", "dashboard"],
  weak: ["performance"], saved: ["saved"], bookmark: ["saved"], bookmarks: ["saved"],
  profile: ["profile"], password: ["password", "profile"], mobile: ["profile"], settings: ["profile"],
  syllabus: ["syllabus"], contents: ["syllabus"],
  pattern: ["pattern"], marking: ["pattern"], negative: ["pattern"], scheme: ["pattern"], marks: ["pattern"],
  duration: ["pattern"], eligibility: ["examinfo"], seats: ["examinfo"], qualification: ["examinfo"], age: ["examinfo"],
  notice: ["notifications"], notices: ["notifications"], notification: ["notifications"], news: ["current"], affairs: ["current"], research: ["research"], rnd: ["research"],
  date: ["notifications"], dates: ["notifications"], admit: ["notifications"], vacancy: ["examinfo", "notifications"],
  vacancies: ["examinfo", "notifications"], recruitment: ["notifications"], advt: ["notifications"], form: ["notifications"],
  guide: ["guide"], strategy: ["guide"], tips: ["guide"], prepare: ["guide"], preparation: ["guide"], books: ["guide"],
  booklist: ["guide"], roadmap: ["guide"],
  contact: ["contact"], help: ["contact", "about"], support: ["contact"], call: ["contact"], whatsapp: ["contact"],
  complaint: ["contact"], refund: ["refund"], cancel: ["refund"], privacy: ["privacy"], terms: ["terms"],
  free: ["free"], demo: ["free"], trial: ["free"], sample: ["free", "sample"],
  about: ["about"], home: ["home"], main: ["home"],
  // Exams
  bihar: ["bpsc"], rajasthan: ["rpsc"], aae: ["rpsc"], up: ["uppsc"], aieea: ["icar"], jrf: ["icar"],
  t3: ["icarta"], t4: ["icarta"], asrb: ["icarta"], ta: ["icarta"], am: ["cwc"],
  // Subjects and areas
  swce: ["soil", "conservation", "watershed"], swc: ["soil", "conservation"], watershed: ["watershed", "soil"],
  fmp: ["machinery", "power"], fm: ["machinery"], tractor: ["machinery", "tractors"], tractors: ["machinery"],
  machine: ["machinery"], machines: ["machinery"],
  pfe: ["processing", "food", "post"], processing: ["processing"], food: ["food", "processing"], dairy: ["dairy", "processing"],
  postharvest: ["post", "processing"], ide: ["irrigation", "drainage"], iwm: ["irrigation"], drip: ["irrigation"],
  rest: ["renewable", "energy"], renewable: ["renewable"], solar: ["renewable", "energy"], biogas: ["renewable", "energy"],
  gs: ["general", "gs"], gk: ["general", "gk", "state", "current"], current: ["current"], maths: ["math", "maths", "aptitude"],
  math: ["math", "maths"], aptitude: ["aptitude", "math"], reasoning: ["reasoning", "math"],
  english: ["english"], hindi: ["hindi", "हिंदी", "हिन्दी"], "हिंदी": ["hindi", "हिन्दी"], "हिन्दी": ["hindi", "हिंदी"],
  workshop: ["workshop", "basic"], survey: ["surveying"], surveying: ["surveying"],
};

/** Phrases first, so "old question paper" or "test series" become one meaning before words are split. */
const PHRASES: [RegExp, string][] = [
  [/previous[\s-]*years?/g, "pyq"], [/question\s*papers?/g, "pyq"], [/old\s*papers?/g, "pyq"],
  [/full[\s-]*length/g, "full"], [/chapter[\s-]*wise/g, "chapter"], [/topic[\s-]*wise/g, "chapter"],
  [/test\s*series/g, "pack"], [/sign\s*in|log\s*in/g, "login"], [/sign\s*up/g, "signup"],
  [/exam\s*dates?/g, "notice"], [/admit\s*cards?/g, "notice"], [/how\s*to\s*prepare/g, "guide"],
  [/uttar\s*pradesh/g, "uppsc"], [/central\s*water(\s*commission)?/g, "cwc"], [/technical\s*assistant/g, "icar ta"],
  [/soil\s*(and|&)?\s*water/g, "swc"], [/farm\s*machinery/g, "fm"], [/post[\s-]*harvest/g, "pfe"],
  [/food\s*processing/g, "pfe"], [/general\s*studies/g, "gs"], [/general\s*knowledge/g, "gk"],
  [/renewable\s*energy/g, "rest"], [/icar\s*(ta|t-?3|t-?4)\b/g, "icarta"], [/my\s*tests?/g, "my tests"],
];

const norm = (s: string) => s.toLowerCase().normalize("NFC");
const words = (s: string) => norm(s).split(/[^\p{L}\p{M}\p{N}_]+/u).filter(Boolean);

export function queryWords(q: string): string[] {
  let s = norm(q);
  for (const [re, to] of PHRASES) s = s.replace(re, ` ${to} `);
  return words(s);
}

/** Score an item for the query words; 0 = no match (every query word must match something). */
export function score(item: SearchItem, qs: string[]): number {
  if (!qs.length) return 0;
  const title = words(item.t);
  const rest = words(`${item.s ?? ""} ${item.k ?? ""} ${item.g}`);
  let total = 0;
  for (const q of qs) {
    const alts = [q, ...(ALIASES[q] ?? [])];
    // One- and two-letter words ("up", "ta", "ag") must match a whole word, not the start of every longer one.
    const hit = (list: string[], a: string) => list.some((w) => (a.length <= 2 ? w === a : w.startsWith(a)));
    if (title.some((w) => w === q)) total += 6;
    else if (hit(title, q)) total += 4;
    else if (alts.some((a) => hit(title, a))) total += 3;
    else if (alts.some((a) => hit(rest, a))) total += 1;
    else return 0;
  }
  if (norm(item.t).startsWith(qs[0])) total += 2;
  return total * 10 + (item.p ?? 0);
}

export function search(items: SearchItem[], q: string, limit = 12): SearchItem[] {
  const qs = queryWords(q);
  return items.map((item) => [item, score(item, qs)] as const).filter(([, s]) => s > 0)
    .sort((a, b) => b[1] - a[1] || a[0].t.length - b[0].t.length).slice(0, limit).map(([item]) => item);
}

/** Pages that are always there. The exam-specific ones come from /search-index. */
export const PAGES: SearchItem[] = [
  { t: "Home", h: "/", g: "Pages", k: "home start main", p: 9 },
  { t: "Free tests", h: "/demo", g: "Pages", k: "free demo trial sample tests", p: 8 },
  { t: "Mock tests", s: "All exams", h: "/mock-tests", g: "Pages", k: "mock tests full chapter practice", p: 8 },
  { t: "Previous-year papers (PYQ)", s: "All exams", h: "/papers", g: "Pages", k: "pyq previous papers old question", p: 8 },
  { t: "Exam info", s: "Eligibility, seats, age limit and dates", h: "/exam-info", g: "Pages", k: "examinfo eligibility qualification degree seats vacancy age limit dates apply", p: 7 },
  { t: "Syllabus", s: "All exams", h: "/syllabus", g: "Pages", k: "syllabus topics", p: 8 },
  { t: "Daily quiz", s: "5 previous-year questions a day, free", h: "/daily-quiz", g: "Pages", k: "quiz daily today", p: 7 },
  { t: "Try 10 questions", s: "No sign-up needed", h: "/try", g: "Pages", k: "try free sample questions without login demo", p: 7 },
  { t: "Previous-year questions with answers", s: "One page per question, with solution", h: "/pyq", g: "Pages", k: "pyq answer key solution previous year question", p: 7 },
  { t: "Test series (packs and prices)", h: "/series", g: "Pages", k: "pack price buy series fees", p: 7 },
  { t: "All exams: pattern and marking", h: "/exams", g: "Pages", k: "exams pattern marking", p: 6 },
  { t: "Preparation guides", h: "/guides", g: "Pages", k: "guide strategy tips books", p: 6 },
  { t: "Exam notifications", s: "Dates, forms, admit cards, results", h: "/notices", g: "Pages", k: "notifications notices", p: 6 },
  { t: "Agriculture current affairs", s: "News notes month by month", h: "/current-affairs", g: "Pages", k: "current affairs news gk agriculture", p: 6 },
  { t: "Research and development", s: "Agriculture research papers: machinery, vision, VLM, satellite, irrigation", h: "/research", g: "Pages", k: "research papers paper r&d ai vlm vision satellite remote sensing machinery robot irrigation soil", p: 5 },
  { t: "About us", s: "What we provide", h: "/about", g: "Pages", k: "about who help what", p: 5 },
  { t: "Contact us", h: "/contact", g: "Pages", k: "contact help support email", p: 5 },
  { t: "Sample result report", h: "/sample-result", g: "Pages", k: "sample result report analysis", p: 4 },
  { t: "My dashboard", h: "/student", g: "Your account", k: "dashboard account", p: 7 },
  { t: "My tests", h: "/student/tests", g: "Your account", k: "my tests started taken resume", p: 6 },
  { t: "My performance", s: "Scores, ranks, weak topics", h: "/student/performance", g: "Your account", k: "performance results score rank weak", p: 5 },
  { t: "Saved questions", h: "/student/saved", g: "Your account", k: "saved bookmark questions", p: 4 },
  { t: "My exams", s: "Choose the exams you are preparing for", h: "/student/exams", g: "Your account", k: "my exams choose", p: 4 },
  { t: "My purchases", h: "/student/purchases", g: "Your account", k: "purchases payment pack bought", p: 4 },
  { t: "Profile and password", h: "/student/profile", g: "Your account", k: "profile password email mobile name", p: 4 },
  { t: "Log in", h: "/login", g: "Your account", k: "login signin", p: 3 },
  { t: "Sign up", s: "Free account", h: "/signup", g: "Your account", k: "sign signup register", p: 3 },
  { t: "Forgot password", h: "/forgot-password", g: "Your account", k: "password reset forgot", p: 2 },
  { t: "Refund and cancellation", h: "/refund-policy", g: "Policies", k: "refund cancel", p: 1 },
  { t: "Privacy policy", h: "/privacy", g: "Policies", k: "privacy", p: 1 },
  { t: "Terms of use", h: "/terms", g: "Policies", k: "terms", p: 1 },
];

/** Shown before anything is typed. */
export const DEFAULTS = ["/", "/demo", "/mock-tests", "/papers", "/syllabus", "/daily-quiz", "/series", "/student"];
