import type { Metadata } from "next";
import { ContactBlock, PolicyPage, SITE } from "@/components/Policy";

export const metadata: Metadata = { title: "Refund and cancellation policy" };

export default function Refunds() {
  return (
    <PolicyPage title="Refund and cancellation policy">
      <p>Our packs are digital: access to online tests starts as soon as payment succeeds. Please try the free tests
        of your exam before buying, so you know what you are paying for.</p>

      <h2>1. Delivery</h2>
      <p>Nothing is shipped. A pack is added to your account immediately after a successful payment, and you can see
        it under “My dashboard” and “Purchases”. If it does not appear within 30 minutes, contact us with your
        payment reference and we will add it or refund you.</p>

      <h2>2. When you get a full refund</h2>
      <ul>
        <li><b>Within 7 days of purchase, if you have not started any paid test of that pack.</b> (Free tests do not
          count.)</li>
        <li>Money taken twice for the same order, or money taken but the pack never given to your account.</li>
        <li>A pack that we withdraw before its validity ends (you get a proportionate refund for the unused
          period).</li>
      </ul>

      <h2>3. When refunds are not given</h2>
      <ul>
        <li>After a paid test of the pack has been started, or after 7 days from purchase.</li>
        <li>For a change of mind about the exam, failing to use the pack within its validity, or problems with your
          own device or internet connection.</li>
        <li>For accounts suspended for breaking the <a href="/terms">terms of use</a> (for example sharing an
          account or copying content).</li>
      </ul>

      <h2>4. Cancellation</h2>
      <p>Packs are one-time purchases, not subscriptions: nothing renews or is charged again automatically, so
        there is nothing to cancel. You can ask for a refund under the rules above.</p>

      <h2>5. How to ask and how long it takes</h2>
      <p>Write to us using the contact details below with your registered email or mobile number and the payment
        reference. We reply within 2 working days. Approved refunds are sent back to the original payment method
        (to the same UPI account for a UPI payment, or through Razorpay for online checkout) within 5–7 working days (your bank may take a few more days to show it).</p>

      <h2>6. Contact</h2>
      <ContactBlock />
    </PolicyPage>
  );
}
