import Link from "next/link";
import { connection } from "next/server";
import ContactForm from "@/components/ContactForm";
import Icon from "@/components/Icon";
import Logo from "@/components/Logo";
import { WhatsAppLink, WhatsAppLogo, whatsappHelp } from "@/components/WhatsApp";
import { INSTAGRAM_URL, LINKEDIN_URL, TELEGRAM_URL, WHATSAPP_CHANNEL_URL } from "@/lib/site";

/**
 * Site footer with contact details. They come from the server's environment
 * (CONTACT_EMAIL, CONTACT_PHONE, CONTACT_WHATSAPP, CONTACT_ADDRESS, CONTACT_HOURS),
 * read on each request so they can change without a rebuild and stay out of the repo.
 */
export default async function SiteFooter() {
  await connection();
  // Sample values (example.com, 00000 numbers, "Your office address") are never shown: a detail is
  // listed only once it is real, so placeholders cannot reach the live site.
  const real = (v?: string) => {
    const s = v?.trim();
    if (!s || /example\.(com|in|org)|your office address/i.test(s)) return undefined;
    const digits = s.replace(/\D/g, "").replace(/^91(?=\d{10}$)/, "");
    if (digits && /^0+$/.test(digits)) return undefined; // +91 00000 00000
    return s;
  };
  const email = real(process.env.CONTACT_EMAIL);
  const phone = real(process.env.CONTACT_PHONE);
  const whatsapp = whatsappHelp();
  const address = real(process.env.CONTACT_ADDRESS);
  const hours = email || phone || whatsapp || address ? process.env.CONTACT_HOURS?.trim() : undefined;
  const digits = (v: string) => v.replace(/[^\d+]/g, "");
  const any = email || phone || whatsapp || address;

  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div>
          <div className="brand"><Logo size={26} /> AgriEngg</div>
          <p className="muted small">
            Syllabus, previous-year papers and mock tests for GATE AG, ICAR PG, BPSC, RPSC, UPPSC and other
            Agricultural Engineering examinations.
          </p>
          <div className="footer-social">
            <a href={INSTAGRAM_URL} target="_blank" rel="noopener noreferrer" aria-label="AgriEngg on Instagram" title="Instagram">
              <InstagramLogo />
            </a>
            <a href={TELEGRAM_URL} target="_blank" rel="noopener noreferrer" aria-label="AgriEngg on Telegram" title="Telegram">
              <TelegramLogo />
            </a>
            <a href={WHATSAPP_CHANNEL_URL} target="_blank" rel="noopener noreferrer" aria-label="AgriEngg channel on WhatsApp" title="WhatsApp channel">
              <WhatsAppLogo size={32} />
            </a>
            <a href={LINKEDIN_URL} target="_blank" rel="noopener noreferrer" aria-label="AgriEngg on LinkedIn" title="LinkedIn">
              <LinkedInLogo />
            </a>
          </div>
        </div>
        <div>
          <h4>Explore</h4>
          <ul className="footer-links">
            <li><Link href="/demo">Free tests</Link></li>
            <li><Link href="/syllabus">Syllabus</Link></li>
            <li><Link href="/exam-info">Exam info</Link></li>
            <li><Link href="/mock-tests">Mock tests</Link></li>
            <li><Link href="/help">Help: how it works</Link></li>
            <li><Link href="/guides">Preparation guides</Link></li>
            <li><Link href="/notices">Exam notifications</Link></li>
            <li><Link href="/series">Test series</Link></li>
            <li><Link href="/student">My dashboard</Link></li>
            <li><Link href="/about">About us</Link></li>
            <li><Link href="/sample-result">Sample result report</Link></li>
          </ul>
        </div>
        <div>
          <h4>Contact us</h4>
          {any ? (
            <ul className="contact">
              {email && <li><Icon name="mail" size={17} /> <a href={`mailto:${email}`}>{email}</a></li>}
              {whatsapp && (
                <li className="contact-whatsapp"><WhatsAppLink to={whatsapp} /> <span className="muted small">WhatsApp messages only</span></li>
              )}
              {phone && <li><Icon name="phone" size={17} /> <a href={`tel:${digits(phone)}`}>{phone}</a></li>}
              {address && <li><Icon name="pin" size={17} /> {address}</li>}
              {hours && <li className="muted small">{hours}</li>}
            </ul>
          ) : (
            <p className="muted small">Contact details will be added soon.</p>
          )}
        </div>
      </div>
      <details className="footer-form">
        <summary>Send us a message</summary>
        <p className="muted small">Questions about tests, packs or your account? Fill in all the fields and we will contact you.</p>
        <ContactForm dark />
      </details>
      <div className="footer-bottom muted small">
        © {new Date().getFullYear()} AgriEngg Mock Tests ·{" "}
        <Link href="/terms">Terms of use</Link> · <Link href="/privacy">Privacy policy</Link> ·{" "}
        <Link href="/refund-policy">Refund and cancellation</Link> · <Link href="/contact">Contact us</Link>
      </div>
    </footer>
  );
}

function InstagramLogo() {
  return (
    <svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true">
      <defs>
        <linearGradient id="instagram-colours" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0" stopColor="#feda75" /><stop offset="0.3" stopColor="#fa7e1e" />
          <stop offset="0.55" stopColor="#d62976" /><stop offset="0.8" stopColor="#962fbf" /><stop offset="1" stopColor="#4f5bd5" />
        </linearGradient>
      </defs>
      <rect width="24" height="24" rx="6" fill="url(#instagram-colours)" />
      <g fill="none" stroke="#fff" strokeWidth="1.7">
        <rect x="4.6" y="4.6" width="14.8" height="14.8" rx="4.4" /><circle cx="12" cy="12" r="3.5" />
      </g>
      <circle cx="16.3" cy="7.7" r="1.05" fill="#fff" />
    </svg>
  );
}

function LinkedInLogo() {
  return (
    <svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true">
      <rect width="24" height="24" rx="4" fill="#0a66c2" />
      <circle cx="6.9" cy="7" r="1.75" fill="#fff" />
      <path fill="#fff" d="M5.4 9.9h3v8.7h-3zM10.2 9.9H13v1.2c.5-.8 1.5-1.4 2.8-1.4 2.6 0 3.4 1.6 3.4 4.1v4.8h-3v-4.3c0-1.2-.2-2.1-1.4-2.1s-1.6.9-1.6 2.1v4.3h-3z" />
    </svg>
  );
}

function TelegramLogo() {
  return (
    <svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="12" fill="#29a9eb" />
      <path fill="#fff" d="M5.4 11.8 17 7.3c.6-.2 1 .1.9.8l-2 9.2c-.1.7-.5.8-1.1.5l-3-2.2-1.5 1.4c-.2.2-.3.3-.6.3l.2-3.1 5.6-5c.2-.2 0-.3-.4-.1l-6.9 4.3-3-.9c-.6-.2-.6-.6.2-.7z" />
    </svg>
  );
}
