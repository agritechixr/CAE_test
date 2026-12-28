import { connection } from "next/server";
import Icon from "@/components/Icon";
import { WhatsAppLink, whatsappHelp } from "@/components/WhatsApp";

/**
 * Under the login, sign-up and password pages: where to write if something goes wrong (no code, cannot log in).
 * The email, WhatsApp number and Telegram link come from the server's environment (CONTACT_EMAIL, CONTACT_WHATSAPP,
 * CONTACT_TELEGRAM), as in the footer, so they stay out of the repository and can change without a rebuild. Nothing is shown until one is set.
 */
export default async function AuthHelp() {
  await connection();
  const real = (v?: string) => {
    const s = v?.trim();
    return s && !/example\.(com|in|org)/i.test(s) ? s : undefined;
  };
  const email = real(process.env.CONTACT_EMAIL);
  const tg = real(process.env.CONTACT_TELEGRAM);
  const telegram = tg && /^https:\/\/t\.me\/[\w+/-]+$/.test(tg) ? tg : undefined;
  const whatsapp = whatsappHelp();
  if (!email && !telegram && !whatsapp) return null;
  return (
    <div className="auth-help">
      <b>Facing any problem? Connect with us here.</b> No code, or a code that does not work? Write to us and we will help.
      <ul>
        {email && (
          <li><Icon name="mail" size={16} /> Email:{" "}
            <a href={`mailto:${email}?subject=${encodeURIComponent("Help with login or sign-up")}`}>{email}</a></li>
        )}
        {whatsapp && (
          <li><WhatsAppLink to={whatsapp} size={20} /> <span className="muted small">WhatsApp messages only</span></li>
        )}
        {telegram && (
          <li><Icon name="message" size={16} /> Telegram:{" "}
            <a href={telegram} target="_blank" rel="noopener noreferrer">{telegram.replace("https://", "")}</a></li>
        )}
      </ul>
    </div>
  );
}
