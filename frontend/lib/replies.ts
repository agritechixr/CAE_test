// Ready messages for the owner: pick one, change a word if needed, then send it by email or WhatsApp.

export type Recipient = {
  name: string; email: string; phone?: string;
  email_verified?: boolean; primary_exam?: string | null;
  tests_started?: number; tests_finished?: number; paid_orders?: number;
  unpaid_checkouts?: string[]; tags?: string[];
  message?: string; // what they wrote in the contact form, when this is an answer to it
};

export type Reply = { key: string; label: string; subject: string; body: string; suggested: boolean };

const SITE = "https://agriengg-tests.in";
const SIGN = "Regards,\nAgriEngg Mock Tests\nagriengg-tests.in";

export function firstName(name: string): string {
  const word = name.trim().split(/\s+/)[0] || "Student";
  return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase(); // VINEETA -> Vineeta
}

/** Every ready message for this person, the ones that fit them first. */
export function repliesFor(p: Recipient): Reply[] {
  const started = p.tests_started ?? 0;
  const finished = p.tests_finished ?? 0;
  const known = p.tests_started !== undefined; // the Users and Messages pages do not know about tests
  const confirmed = p.email_verified ?? !p.tags?.includes("Email not confirmed");
  const unpaid = !p.paid_orders && p.unpaid_checkouts?.length ? p.unpaid_checkouts[0] : null;
  const inactive = !!p.tags?.includes("Inactive 30+ days");
  const exam = p.primary_exam ? p.primary_exam.replaceAll("_", " ") : null;
  const tests = p.primary_exam ? `${SITE}/mock-tests/${p.primary_exam}` : `${SITE}/mock-tests`;

  const make = (key: string, label: string, suggested: boolean, subject: string, ...lines: string[]): Reply => ({
    key, label, suggested, subject, body: [`Hi ${firstName(p.name)},`, ...lines, SIGN].join("\n\n"),
  });

  const all = [
    make("answer", "Answer to their message", !!p.message, "Re: your message to AgriEngg Mock Tests",
      "Thank you for writing to us.",
      "[Write your answer here]",
      "If you need anything else, just reply to this message."),
    make("verify", "Email not confirmed", !confirmed, "Please confirm your email to start your tests",
      "Thank you for joining AgriEngg Mock Tests! Your account is made, but your email address is not confirmed yet.",
      `To confirm it:\n1. Open ${SITE}/login\n2. Enter your email address, ${p.email}, and press "Send OTP"\n3. Type the 6-digit code from our email`,
      "If you can't see the code, please look in your Spam and Promotions folders.",
      `If your email address above has a spelling mistake, log in with your mobile number instead, and press "Wrong email? Correct it" on the code page. You will need the password you chose at sign-up.`),
    make("code", "Login code (OTP) not coming", false, "Help with your login code",
      "Sorry for the trouble with your login code.",
      `Please try this:\n1. Look in your Spam and Promotions folders\n2. Check that this email address is correct: ${p.email}\n3. Wait one minute, then ask for a new code and use only the newest one. Each code works for 5 minutes`,
      "If it still does not come, reply with a screenshot and we will help you. Please do not send us the code itself."),
    make("checkout", "Payment not finished", !!unpaid, "Can we help with your payment?",
      `We saw that you started to buy ${unpaid ?? "a test pack"}, but the payment was not finished.`,
      "Did you have a problem? Reply and tell us what happened, and we will help you.",
      "If money was cut from your account, please send us the date, the time and the payment ID. Please do not send your card number, PIN or OTP."),
    make("unfinished", "Test started, not finished", started > finished, "Your test is not finished yet",
      "You started a test on AgriEngg Mock Tests, but did not finish it.",
      `You can open your tests here: ${SITE}/student`,
      "If something went wrong during the test, reply and tell us. We will look into it."),
    make("first", "No test yet", known && confirmed && started === 0, `Start with your first ${exam ? `${exam} ` : ""}test`,
      "Thank you for joining AgriEngg Mock Tests!",
      `You have not taken a test yet. A chapter test of about 30 questions is a good way to start: ${tests}`,
      "After the test you can see your score and read why each answer is right.",
      "If you need help to choose a test, just reply."),
    make("back", "Away for a long time", inactive && confirmed, "How is your preparation going?",
      "We have not seen you on AgriEngg Mock Tests for some time. How is your preparation going?",
      `You can start again with one short chapter test: ${tests}`,
      "If something on the website did not work for you, please tell us. We read every reply."),
    make("feedback", "Ask for feedback", finished > 0, "How was your test?",
      "Thank you for practising on AgriEngg Mock Tests!",
      "How was your experience? Please tell us one thing you liked and one thing we should improve.",
      "Your reply will help us make better tests for you."),
    make("thanks", "Thank a customer", !!p.paid_orders, "Thank you for buying a test pack",
      "Thank you for buying a test pack from AgriEngg Mock Tests!",
      `You can open your tests here: ${SITE}/student`,
      "If a test does not open or you find a mistake in a question, reply and we will check it."),
    make("fixed", "Problem is fixed", false, "Your problem is fixed",
      "Thank you for telling us about the problem. It is fixed now.",
      "Please refresh the page and try again. If you still see it, reply with a screenshot.",
      "Sorry for the trouble."),
    make("question", "Mistake in a question", false, "Thank you for reporting a question",
      "Thank you for telling us about a mistake in a question. We are checking it.",
      "If it is wrong, we will correct it. If you can, please send the test name and the question number."),
    make("offer", "Special offer", false, "A special offer from AgriEngg Mock Tests",
      "Thank you for practising with us! Here is a special offer for you:",
      "[Write the offer here]"),
    make("blank", "Write my own", false, "AgriEngg Mock Tests", "[Write your message here]"),
  ];
  // Leave out what cannot fit: an answer when they did not write, "confirm your email" when it is confirmed.
  const fits = all.filter((r) => r.suggested || (r.key !== "answer" && !(r.key === "verify" && confirmed)));
  const suggested = fits.filter((r) => r.suggested);
  const others = fits.filter((r) => !r.suggested);
  if (!suggested.length) others.sort((x, y) => Number(y.key === "blank") - Number(x.key === "blank"));
  return [...suggested, ...others];
}

/** Still has a "[Write … here]" place to fill in. */
export const unfilled = (body: string) => /\[Write [^\]]*\]/.test(body);

const q = encodeURIComponent;
export const gmailUrl = (to: string, subject: string, body: string) =>
  `https://mail.google.com/mail/?view=cm&fs=1&to=${q(to)}&su=${q(subject)}&body=${q(body)}`;
export const mailtoUrl = (to: string, subject: string, body: string) =>
  `mailto:${to}?subject=${q(subject)}&body=${q(body.replaceAll("\n", "\r\n"))}`;
export const whatsappUrl = (phone: string, body: string) => `https://wa.me/91${phone}?text=${q(body)}`;
