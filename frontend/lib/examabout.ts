/** Who can apply, seats, dates and the official website of each exam: the "About this exam" box.
 *  Take facts only from the official notice. When they come from elsewhere, say so in `unchecked`. */
export type ExamAbout = {
  glance?: string[];       // the short line that always shows: seats, degree
  applyBy?: string;        // last day to apply (ISO): "open until" that day, "closed" after it
  exam?: { text: string; days?: string[]; by?: string }; // for the table on the home page; days: the exam days (ISO); by: end of the month, when only that is known
  rows?: [string, string][];
  site: { name: string; url: string };
  notice?: { label: string; url: string }; // the official notice itself, when it has a steady address
  checked?: string;        // when we last read the notice (ISO)
  unchecked?: string;      // what we could not confirm officially
};

const ABOUT: Record<string, ExamAbout> = {
  GATE_AG: {
    glance: ["Any degree, 3rd year onwards", "No age limit"],
    applyBy: "2026-10-16",
    exam: { text: "7 February 2027 (tentative)", days: ["2027-02-07"] },
    rows: [
      ["Who can appear", "Students in the 3rd year or above of any undergraduate degree, and anyone who has completed a government-approved degree (engineering, technology, science, agriculture and others)."],
      ["Age limit", "None. You can take GATE as many times as you like."],
      ["Seats", "GATE has no seats of its own. Your score, valid for 3 years, is used for M.Tech admission and by some government companies for jobs."],
      ["Exam date", "Agricultural Engineering (AG): Sunday 7 February 2027, 2:30 pm to 5:30 pm (tentative)."],
      ["Next dates", "Exam city: 4 January 2027. Admit card: not announced. Result: 19 March 2027."],
    ],
    site: { name: "gate2027.iitm.ac.in", url: "https://gate2027.iitm.ac.in/" },
    checked: "2026-12-29",
  },
  ICAR_T3_T4: {
    glance: ["1,393 seats, 42 in Agricultural Engineering", "Degree or diploma"],
    applyBy: "2026-12-17",
    exam: { text: "February 2027 (day not announced)", by: "2027-02-28" },
    rows: [
      ["Seats", "1,393 in all: 1,254 for T-3 and 139 for T-4 (number is tentative)."],
      ["Seats by subject", "Agriculture 772 (T-3 699, T-4 73) · Agricultural Engineering 42 (T-3 only) · Animal Science 124 · Fisheries 97 · Home Science 7. The rest are for Civil, Electrical, Electronics, Library and IT."],
      ["Agricultural Engineering group", "B.Tech/B.E. or three-year Diploma in Agricultural Engineering, Mechanical Engineering, Textile Technology or Fibre Processing Engineering."],
      ["Agriculture group", "Bachelor's degree in Agriculture, Horticulture, Agricultural Engineering, Agro-forestry, Food Science, Biotechnology, Environmental Science, Home/Community Science or Natural Farming."],
      ["Other groups here", "Animal Science: B.V.Sc & A.H. Fisheries: B.F.Sc. Home Science: Bachelor's degree in Home/Community Science."],
      ["Age limit", "21 to 30 years on 17 December 2026. SC/ST get 5 years more, OBC (non-creamy layer) 3, persons with disability 10."],
      ["Exam date", "Prelims in February 2027; the day is not announced. Mains date will come later."],
    ],
    site: { name: "asrb.gov.in", url: "https://asrb.gov.in/" },
    checked: "2026-12-29",
  },
  BPSC_AE: {
    glance: ["50 seats", "Degree in Agricultural Engineering"],
    applyBy: "2027-01-12",
    exam: { text: "Not announced" },
    rows: [
      ["Post", "Assistant Director (Agricultural Engineering), Bihar Agriculture Service Category 2, Pay Level 9. Advertisement 17/2026."],
      ["Seats", "50: General 25, Backward Class 9, Extremely Backward Class 7, EWS 5, SC 4, ST 0. 35% of the seats are for women. The number can change."],
      ["Who can apply", "Bachelor's degree in Agricultural Engineering from a recognised agricultural university, institute or central university (agriculture faculty). Reservation is only for residents of Bihar."],
      ["Age limit", "At least 21 years on 1 August 2026. Upper limit: General men 37; General women, BC and EBC 40; SC/ST 42. Some groups get more; see the notice."],
      ["Last date", "Pay the fee by 11 January 2027 and send the form by 12 January 2027. Fee ₹100 (₹200 more if you do not give an Aadhaar number)."],
      ["Selection", "Written exam, then an interview of 50 marks. General Hindi is only for passing (30 marks needed)."],
      ["Exam date", "Not announced."],
    ],
    site: { name: "bpsc.bihar.gov.in", url: "https://bpsc.bihar.gov.in/" },
    notice: { label: "Official notice (PDF, Hindi)", url: "https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/Agriculture-Advt-No.-17-to-21-2026_BPSC-20261126-mj9cbs.pdf" },
    checked: "2026-12-29",
  },
  UPSSSC_JE_AG: {
    glance: ["134 seats", "Diploma in Agricultural Engineering"],
    applyBy: "2026-10-07",
    exam: { text: "10 January 2027", days: ["2027-01-10"] },
    rows: [
      ["Post", "Junior Engineer (Agriculture), Pay Level 6. Advertisement 19-Exam/2026."],
      ["Seats", "134: General 54, OBC 43, SC 23, EWS 13, ST 1."],
      ["Who can apply", "High School and a three-year Diploma in Agricultural Engineering (U.P. Board of Technical Education or equal), with a PET 2025 score card."],
      ["Age limit", "18 to 40 years on 1 July 2026. Reserved groups get more under U.P. rules."],
      ["Exam date", "10 January 2027."],
    ],
    site: { name: "upsssc.gov.in", url: "https://upsssc.gov.in/" },
    unchecked: "The seats, qualification and age here come from job news websites that agree with each other. We could not open the official notice, so please check it yourself.",
  },
  MPESB_G3_AE: {
    glance: ["12 seats for Agricultural Engineering", "Degree in Agricultural Engineering"],
    applyBy: "2026-10-27",
    exam: { text: "Not confirmed" },
    rows: [
      ["Post", "Mechanical Assistant (Sub Engineer), post code 045, Directorate of Agricultural Engineering, Bhopal."],
      ["Seats", "12: ST 5, General 3, EWS 3, OBC 1, SC 0. 4 of the 12 are for women. The whole Group-3 recruitment has 1,700 seats."],
      ["Who can apply", "Graduate degree in Agricultural Engineering: the rulebook asks for a degree for this post, not a diploma. You must also be registered at an employment exchange in Madhya Pradesh."],
      ["Age limit", "18 to 40 years on 1 January 2026. Up to 45 for women, SC, ST and OBC of Madhya Pradesh, persons with disability and government staff."],
      ["Exam date", "Not confirmed. The rulebook said 7 October 2026; job news websites say it moved to December 2026 or January 2027."],
    ],
    site: { name: "esb.mp.gov.in", url: "https://esb.mp.gov.in/" },
    checked: "2026-12-29",
    unchecked: "The second application window (13 to 27 October 2026) and the new exam month come from job news websites, not from the rulebook.",
  },
  NSC_DT_AE: {
    glance: ["12 seats", "Diploma in Agricultural or Mechanical Engineering"],
    applyBy: "2027-01-08",
    exam: { text: "21 February 2027 (tentative)", days: ["2027-02-21"] },
    rows: [
      ["Post", "Diploma Trainee (Agricultural Engineering), National Seeds Corporation. Advertisement RECTT/2/NSC/2026."],
      ["Seats", "12: General 6, OBC 4, EWS 1, SC 1, ST 0."],
      ["Who can apply", "Three-year Diploma in Agricultural or Mechanical Engineering with at least 55% marks, and knowledge of computers (MS Office). It must be a full-time course, finished by 8 January 2027."],
      ["Age limit", "Not above 27 years on 8 January 2027. SC/ST get 5 years more, OBC (non-creamy layer) 3, persons with disability 10."],
      ["Pay", "₹35,002 a month during one year of training. After that you may be taken as Junior Engineer Grade IV (₹22,000 to ₹77,000)."],
      ["Good to know", "Apply for one post only: if you send more than one form, only the last one counts."],
      ["Exam date", "21 February 2027 (tentative)."],
    ],
    site: { name: "indiaseeds.com", url: "https://www.indiaseeds.com/" },
    checked: "2026-12-29",
  },
  OICL_AO_AG: {
    glance: ["10 seats for Agriculture", "B.Sc. Agriculture or B.Tech Agricultural Engineering"],
    applyBy: "2027-01-12",
    exam: { text: "Prelims 25 January 2027, Mains 7 March 2027 (tentative)", days: ["2027-01-25", "2027-03-07"] },
    rows: [
      ["Post", "Administrative Officer (Scale I), Agriculture Specialist, The Oriental Insurance Company. Advertisement OICL/RECRT/DR-AO 2026."],
      ["Seats", "10: General 4, OBC 3, SC 1, ST 1, EWS 1. The whole recruitment has 596 seats. The number can change."],
      ["Who can apply", "B.Sc. Agriculture or B.Tech Agricultural Engineering with at least 60% marks (55% for SC/ST). The result must be out by 30 November 2026. If you have a CGPA, you need a certificate from your university that shows it as a percentage."],
      ["Age limit", "21 to 30 years on 30 November 2026. SC/ST get 5 years more, OBC (non-creamy layer) 3, persons with disability 10."],
      ["Last date", "Apply and pay by 12 January 2027. Fee ₹1,000 (₹250 for SC, ST and persons with disability)."],
      ["Selection", "Prelims, then Mains, then interview. The final list uses the Mains objective test (80%) and the interview (20%)."],
      ["Pay", "Basic pay ₹82,485; about ₹1,17,000 a month in all in metro cities."],
      ["Good to know", "Apply for one post only: if you send more than one form, only the last one counts. You must agree to work for at least 4 years."],
      ["Exam dates", "Prelims 25 January 2027, Mains 7 March 2027 (both tentative)."],
    ],
    site: { name: "orientalinsurance.org.in", url: "https://www.orientalinsurance.org.in/" },
    notice: { label: "Official notice (PDF)", url: "https://oicl-cms-media.s3.ap-south-1.amazonaws.com/ADVERTISEMENT_DR_AO_EXERCISE_2026_GENERALIST_and_SPECIALIST_fdadabfddd.pdf" },
    checked: "2026-12-29",
  },
  CWC_MT_TECH: { site: { name: "cewacor.nic.in", url: "https://cewacor.nic.in/" } },
  RPSC_AE: { site: { name: "rpsc.rajasthan.gov.in", url: "https://rpsc.rajasthan.gov.in/" } },
  UPPSC_AE: { site: { name: "uppsc.up.nic.in", url: "https://uppsc.up.nic.in/" } },
};

export const examAbout = (code: string): ExamAbout | undefined => ABOUT[code];

const nice = (iso: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
export const aboutDate = nice;

/** "Apply by 12 January 2027" up to that day in India, "Applications closed" after it. */
export function applyState(a: ExamAbout, now = new Date()): { open: boolean; text: string } | undefined {
  if (!a.applyBy) return undefined;
  const today = now.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
  return today <= a.applyBy ? { open: true, text: `Apply by ${nice(a.applyBy)}` } : { open: false, text: "Applications closed" };
}

export type ExamDates = { code: string; applyBy: string; open: boolean; exam: string };

/** The table on the home page: the nearest exam on top (its next stage, when it has two); exams without a date come last,
 *  those still open for applications first. A last date that has passed (in India) shows as completed; an exam that is over
 *  leaves the table. */
export function examDates(now = new Date()): ExamDates[] {
  const today = now.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
  return Object.entries(ABOUT).flatMap(([code, { applyBy, exam }]) => {
    const next = exam?.days?.find((d) => d >= today);
    if (!applyBy || !exam || (exam.days && !next)) return [];
    const open = today <= applyBy;
    const near = next ?? (exam.by && exam.by >= today ? exam.by : `9999${open ? applyBy : "~"}`);
    return [{ near, row: { code, applyBy: nice(applyBy), open, exam: exam.text } }];
  }).sort((x, y) => (x.near < y.near ? -1 : x.near > y.near ? 1 : 0)).map((r) => r.row);
}
