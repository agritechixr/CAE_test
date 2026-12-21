import type { Metadata } from "next";
import Link from "next/link";
import { ContactBlock, DOMAIN, PolicyPage, SITE, siteDetails } from "@/components/Policy";

export const metadata: Metadata = { title: "Terms of use" };

export default async function Terms() {
  const d = await siteDetails();
  const owner = d.business ? `${d.business} ("we", "us")` : `the operator of ${SITE} ("we", "us")`;
  return (
    <PolicyPage title="Terms of use">
      <p>These terms apply to the website {DOMAIN} and everything offered on it: the syllabus pages, previous-year
        papers, mock tests, test series (packs), results and analysis. The site is run by {owner}. By creating an
        account or using the site you agree to these terms. If you do not agree, please do not use the site.</p>

      <h2>1. The service</h2>
      <ul>
        <li>{SITE} provides online practice tests for Agricultural Engineering examinations such as GATE AG, ICAR PG,
          BPSC, RPSC, UPPSC and CWC. It is an independent practice platform. It is <b>not</b> connected with, endorsed
          by or acting for IIT, NTA, ICAR, any Public Service Commission, CWC or any other examining body.</li>
        <li>Exam patterns, syllabi and previous-year questions are shown for practice. Always check the official
          notification of your exam. We do not promise any result, rank or selection in any examination.</li>
        <li>Answers to previous-year papers may be worked out by our team where no official key was available, and
          practice questions are written by our team. We try hard to make them correct; if you find a mistake, use
          “Report a problem” on the question and we will check it.</li>
      </ul>

      <h2>2. Your account</h2>
      <ul>
        <li>Give your real name and an email or mobile number that you own. You must be at least 13 years old; if you
          are under 18, use the site with the permission of a parent or guardian.</li>
        <li>One account is for one person. Do not share your login, sell or transfer your account, or let others
          take tests on it. Keep your password and login codes private; you are responsible for activity on your
          account.</li>
        <li>We may suspend or close an account that breaks these terms (for example sharing, copying content or
          trying to break the site). Where a paid pack is closed for such a reason, no refund is due.</li>
      </ul>

      <h2>3. Paid packs</h2>
      <ul>
        <li>A pack gives one account access to the tests listed in it for the validity period shown at purchase
          (for example 365 days), counted from the date of payment. Tests may be added to a pack during its
          validity; a test may be corrected or replaced if an error is found.</li>
        <li>Prices are in Indian rupees and include applicable taxes unless stated otherwise. Payments are made by
          UPI to the UPI ID shown on the pack page, or through our payment partner Razorpay when online checkout is
          offered; we never see or store your card details or UPI PIN.</li>
        <li>Access is given after the payment is confirmed: right away for online checkout, and usually within a
          few hours (at most 1 working day) for a UPI payment once you send its UPI reference number. Refunds follow our{" "}
          <Link href="/refund-policy">refund and cancellation policy</Link>.</li>
      </ul>

      <h2>4. Our content and fair use</h2>
      <ul>
        <li>All questions, solutions, explanations, tests, analysis, text, design and software on the site are owned
          by us or used with permission, and are protected by copyright law. Official syllabus documents and
          previous-year question papers belong to their examining bodies.</li>
        <li>You may use the content only for your own preparation. You must not copy, download, screenshot in bulk,
          record, reproduce, sell, share, publish, or upload it anywhere (including websites, apps, Telegram or
          WhatsApp groups and coaching material), or use automated tools, bots or scrapers on the site.</li>
        <li>The exam screen works in full screen and turns off copying. Trying to get around these measures is a
          breach of these terms.</li>
      </ul>

      <h2>5. Acceptable use</h2>
      <p>Do not try to break into the site or other accounts, interfere with the timer or scoring, overload the
        site, or upload anything unlawful or harmful in reports or messages.</p>

      <h2>6. Availability and liability</h2>
      <ul>
        <li>We aim to keep the site available, but it may sometimes be down for maintenance or because of problems
          beyond our control. Test timers are kept on our server; answers are saved automatically.</li>
        <li>The site is provided “as is”. To the extent the law allows, we are not liable for indirect losses, and
          our total liability for any claim is limited to the amount you paid for the pack concerned.</li>
      </ul>

      <h2>7. Changes</h2>
      <p>We may update these terms. The date at the top shows the latest version; important changes will be shown on
        the site. Using the site after a change means you accept the new terms.</p>

      <h2>8. Law and disputes</h2>
      <p>These terms are governed by the laws of India. Please contact us first so we can try to solve any problem;
        any dispute that cannot be solved will be handled by the competent courts in India
        {d.address ? " having jurisdiction over our registered address" : ""}.</p>

      <h2>9. Contact</h2>
      <ContactBlock />
    </PolicyPage>
  );
}
