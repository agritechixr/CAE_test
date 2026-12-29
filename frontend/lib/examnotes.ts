/** What a student must know about an exam before using its tests, shown on every page of the exam. */
const NOTES: Record<string, { page: string; full: string }> = {
  UPSSSC_JE_AG: {
    page: "Exam: 10 January 2027, 10 am to 12 noon. Our tests cover Agricultural Engineering (65 questions) and Computer (15). "
      + "The 20 questions on Uttar Pradesh are not included: prepare that part separately. "
      + "We have not yet checked the pattern with the official notice.",
    full: "80 of the paper's 100 questions, with rank. The Uttar Pradesh part is not included",
  },
};

export const examNote = (code: string) => NOTES[code]?.page;
export const fullMockNote = (code: string) => NOTES[code]?.full ?? "The whole paper in the real pattern and time, with rank";
