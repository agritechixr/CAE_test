/** What a student must know about an exam before using its tests, shown on every page of the exam. */
const NOTES: Record<string, { page: string; full?: string }> = {
  UPSSSC_JE_AG: {
    page: "Exam: 10 January 2027, 10 am to 12 noon. Our tests cover Agricultural Engineering (65 questions) and Computer (15). "
      + "The 20 questions on Uttar Pradesh are not included: prepare that part separately. "
      + "We have not yet checked the pattern with the official notice.",
    full: "80 of the paper's 100 questions, with rank. The Uttar Pradesh part is not included",
  },
  MPESB_G3_AE: {
    page: "Section A (100 questions) has GK, Hindi, English, Mathematics, Reasoning, Science and Computer; Section B (100) is "
      + "Agricultural Engineering. The Board's rulebook gives no topics for Agricultural Engineering and no marks for each subject "
      + "of Section A, so the topics and the equal split here are our own. There is no separate part on Madhya Pradesh yet. "
      + "See your admit card for the exam date.",
  },
  NSC_DT_AE: {
    page: "Exam: 21 February 2027 (tentative). For the Diploma Trainee (Agricultural Engineering) post. The notice names five technical "
      + "areas; the topics inside them are our own list. The current affairs part of our tests has questions on schemes, awards and "
      + "sports: read the recent news separately.",
  },
  OICL_AO_AG: {
    page: "Prelims: 25 January 2027. Mains: 7 March 2027 (both tentative). For the Agriculture Specialist post. The notice gives no topics "
      + "for the Agriculture section of the Mains, so the topic list and the mix of topics here are our own. The English writing test of the "
      + "Mains (only for passing) is not included. Read recent news on insurance and banking separately.",
  },
};

export const examNote = (code: string) => NOTES[code]?.page;
export const fullMockNote = (code: string) => NOTES[code]?.full ?? "The whole paper in the real pattern and time, with rank";
