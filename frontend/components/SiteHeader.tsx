"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import AuthNav from "@/components/AuthNav";

/** Top bar. On phones the links fold into a menu button. */
export default function SiteHeader() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  useEffect(() => setOpen(false), [pathname]);

  return (
    <header>
      <nav className={open ? "open" : ""}>
        <Link href="/" className="brand">🌾 AgriEngg Mock Tests</Link>
        <button className="menu-toggle" aria-expanded={open} aria-controls="site-links" onClick={() => setOpen(!open)}>
          {open ? "✕" : "☰"}<span className="sr-only">Menu</span>
        </button>
        <div className="nav-links" id="site-links" onClick={(e) => (e.target as HTMLElement).closest("a") && setOpen(false)}>
          <Link href="/demo" className="nav-demo">🎁 Free tests</Link>
          <Link href="/#syllabus">Syllabus &amp; PYQs</Link>
          <Link href="/#mock-tests">Mock tests</Link>
          <Link href="/series">Test series</Link>
          <AuthNav />
        </div>
      </nav>
    </header>
  );
}
