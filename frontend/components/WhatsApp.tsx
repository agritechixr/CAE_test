/** WhatsApp help number from the server's environment (CONTACT_WHATSAPP), or undefined if it is not a real Indian mobile. */
export function whatsappHelp(): { shown: string; href: string } | undefined {
  const digits = (process.env.CONTACT_WHATSAPP ?? "").replace(/\D/g, "").replace(/^(91|0)(?=\d{10}$)/, "");
  if (!/^[6-9]\d{9}$/.test(digits)) return undefined; // empty, or the sample 00000 00000
  const text = encodeURIComponent("Hello AgriEngg, I need help with: ");
  return { shown: `+91 ${digits.slice(0, 5)} ${digits.slice(5)}`, href: `https://wa.me/91${digits}?text=${text}` };
}

export function WhatsAppLogo({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path fill="#25d366" d="M12 .8A11.1 11.1 0 0 0 2.4 17.5L.8 23.2l5.9-1.5A11.1 11.1 0 1 0 12 .8z" />
      <path fill="#fff" d="M8.7 6.6c-.2-.5-.4-.5-.7-.5h-.6c-.2 0-.6.1-.9.4-.3.3-1.1 1.1-1.1 2.7s1.2 3.1 1.3 3.3c.2.2 2.3 3.6 5.6 4.9 2.8 1.1 3.3.9 3.9.8.6-.1 1.9-.8 2.2-1.5.3-.8.3-1.4.2-1.5-.1-.2-.3-.3-.6-.4l-2.2-1.1c-.3-.1-.5-.2-.8.2l-1 1.3c-.2.2-.4.2-.7.1-.3-.2-1.4-.5-2.6-1.6-1-.9-1.6-1.9-1.8-2.3-.2-.3 0-.5.1-.7l.5-.6.3-.5c.1-.2.1-.4 0-.6z" />
    </svg>
  );
}

/** The green logo and the number: opens a WhatsApp chat. */
export function WhatsAppLink({ to, size = 22 }: { to: { shown: string; href: string }; size?: number }) {
  return (
    <a className="whatsapp-link" href={to.href} target="_blank" rel="noopener noreferrer"
       aria-label={`Message us on WhatsApp: ${to.shown}`} title="Message us on WhatsApp">
      <WhatsAppLogo size={size} />
      <span>{to.shown}</span>
    </a>
  );
}
