import Link from "next/link";
import { connection } from "next/server";

/**
 * Site footer with contact details. They come from the server's environment
 * (CONTACT_EMAIL, CONTACT_PHONE, CONTACT_WHATSAPP, CONTACT_ADDRESS, CONTACT_HOURS),
 * read on each request so they can change without a rebuild and stay out of the repo.
 */
export default async function SiteFooter() {
  await connection();
  const email = process.env.CONTACT_EMAIL?.trim();
  const phone = process.env.CONTACT_PHONE?.trim();
  const whatsapp = process.env.CONTACT_WHATSAPP?.trim();
  const address = process.env.CONTACT_ADDRESS?.trim();
  const hours = process.env.CONTACT_HOURS?.trim();
  const digits = (v: string) => v.replace(/[^\d+]/g, "");
  const any = email || phone || whatsapp || address;

  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div>
          <div className="brand">AgriEngg Mock Tests</div>
          <p className="muted small">
            Syllabus, previous-year papers and mock tests for GATE AG, ICAR PG, BPSC, RPSC, UPPSC and other
            Agricultural Engineering examinations.
          </p>
        </div>
        <div>
          <h4>Explore</h4>
          <ul>
            <li><Link href="/demo">Free tests</Link></li>
            <li><Link href="/syllabus">Syllabus</Link></li>
            <li><Link href="/papers">Previous-year papers</Link></li>
            <li><Link href="/mock-tests">Mock tests</Link></li>
            <li><Link href="/exams">All examinations</Link></li>
            <li><Link href="/series">Test series</Link></li>
            <li><Link href="/student">My dashboard</Link></li>
          </ul>
        </div>
        <div>
          <h4>Contact us</h4>
          {any ? (
            <ul className="contact">
              {email && <li><span aria-hidden>✉</span> <a href={`mailto:${email}`}>{email}</a></li>}
              {phone && <li><span aria-hidden>☎</span> <a href={`tel:${digits(phone)}`}>{phone}</a></li>}
              {whatsapp && (
                <li><span aria-hidden>💬</span> <a href={`https://wa.me/${digits(whatsapp).replace("+", "")}`}
                                                  target="_blank" rel="noopener noreferrer">WhatsApp {whatsapp}</a></li>
              )}
              {address && <li><span aria-hidden>📍</span> {address}</li>}
              {hours && <li className="muted small">{hours}</li>}
            </ul>
          ) : (
            <p className="muted small">Contact details will be added soon.</p>
          )}
        </div>
      </div>
      <div className="footer-bottom muted small">© {new Date().getFullYear()} AgriEngg Mock Tests</div>
    </footer>
  );
}
