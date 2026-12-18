import type { Metadata } from "next";
import { ContactBlock, PolicyPage, SITE } from "@/components/Policy";

export const metadata: Metadata = { title: `Contact us · ${SITE}` };

export default function Contact() {
  return (
    <PolicyPage title="Contact us">
      <p>For questions about tests, packs, payments, refunds, your account or your data, contact us:</p>
      <ContactBlock />
      <p>To report a mistake in a question, use “Report a problem” on the question itself during or after the
        test: it reaches our team with the exact question.</p>
      <p>We reply within 2 working days.</p>
    </PolicyPage>
  );
}
