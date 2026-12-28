import type { Metadata } from "next";
import { ContactBlock, DOMAIN, PolicyPage, SITE, siteDetails } from "@/components/Policy";

export const metadata: Metadata = { title: "Privacy policy" };

export default async function Privacy() {
  const d = await siteDetails();
  return (
    <PolicyPage title="Privacy policy">
      <p>This policy explains what personal data {d.business ?? SITE} collects on {DOMAIN}, why, and your rights. It
        is written to follow India’s Digital Personal Data Protection Act, 2023 and the Information Technology Act,
        2000.</p>

      <h2>1. What we collect</h2>
      <ul>
        <li><b>Account details:</b> your name, email address and/or mobile number, the exams you are preparing for,
          and your password (stored only as a secure one-way hash, never in readable form).</li>
        <li><b>Test activity:</b> the tests you start, your answers, time spent per question, scores, ranks and
          questions you report.</li>
        <li><b>Purchases:</b> the pack bought, the amount, date and the payment reference (the UPI reference
          number and mobile number you send us for a UPI payment, or the reference from Razorpay). Card details and
          your UPI PIN are never seen or stored by us.</li>
        <li><b>Technical data:</b> a login cookie that keeps you signed in, and basic server logs (such as the time of
          a request and the IP address) used for security and to limit abuse.</li>
        <li><b>Visit statistics:</b> the pages you open on this site, the website that sent you here (site name
          only), whether you use a phone, tablet or computer, and your country, linked to a random number kept in
          your browser and, when you are logged in, to your account. We use it to count visitors, to see which
          pages and tests help students, and to contact students about offers they may want. We do not record your
          IP address for this, and browsers set to “Do Not Track” are not counted.</li>
      </ul>
      <p>We do not use advertising or tracking cookies, and we do not sell or rent your data to anyone.</p>

      <h2>2. Why we use it</h2>
      <ul>
        <li>To create your account, let you log in (including sending login codes) and keep the account secure. If you choose
          &ldquo;Continue with Google&rdquo;, Google tells us only your name and email address; we never see your Google password.</li>
        <li>To run your tests, mark them and show results, ranks, percentiles and progress over time. Ranks compare
          scores only; other students never see your name or contact details on the site.</li>
        <li>Each Sunday our Telegram channel may list the week&apos;s top five scores: <b>first name and the initial of the
          last name only</b> (for example &quot;Ravi K.&quot;), with the test and the percentage; never contact details.
          Write to us and we will leave you out.</li>
        <li>To give access to packs you buy, keep payment records required by law, and handle refunds.</li>
        <li>To answer your messages and question reports, and to improve the questions and the site.</li>
        <li>To tell you about packs and offers by email, phone or WhatsApp. You can ask us to stop at any time.</li>
      </ul>

      <h2>3. Who we share it with</h2>
      <ul>
        <li><b>Razorpay</b>, to process payments when online checkout is offered.</li>
        <li>Service providers that host the site or keep encrypted backups and send emails or SMS for us, only as
          needed to provide the service.</li>
        <li>Government or law-enforcement authorities when the law requires it.</li>
      </ul>

      <h2>4. How long we keep it</h2>
      <p>We keep your account and results while your account is open. Payment records are kept as long as tax law
        requires (usually 8 years). If you ask us to delete your account, we delete or anonymise your personal data
        within 30 days, except what the law requires us to keep. Encrypted backups are kept for 14 days and then
        removed. Visit statistics are kept for up to 13 months.</p>

      <h2>5. Security</h2>
      <p>Passwords are hashed, the site is served only over HTTPS, access to data is limited to the people who run
        the site, and backups are encrypted. No system is perfectly secure; if a breach affecting you happens we will
        inform you and the authorities as the law requires.</p>

      <h2>6. Your rights</h2>
      <p>You can ask to see the personal data we hold about you, correct it, or delete your account, and you can
        withdraw consent at any time (we may then be unable to provide the service). To do this, or to raise a
        complaint, contact us below; we reply within 30 days. If you are not satisfied, you may complain to the Data
        Protection Board of India.</p>

      <h2>7. Children</h2>
      <p>The site is meant for students preparing for graduate-level examinations. A user under 18 should use it with
        the consent of a parent or guardian.</p>

      <h2>8. Changes</h2>
      <p>We may update this policy; the date at the top shows the latest version.</p>

      <h2>9. Contact and grievance officer</h2>
      <ContactBlock />
    </PolicyPage>
  );
}
