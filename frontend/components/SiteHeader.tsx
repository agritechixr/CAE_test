"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import AuthNav from "@/components/AuthNav";
import Icon from "@/components/Icon";
import Logo from "@/components/Logo";
import SiteSearch from "@/components/SiteSearch";

/** Top bar. On phones the links fold into a menu button. */
export default function SiteHeader() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  useEffect(() => setOpen(false), [pathname]);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 8);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  // Stays at the top while scrolling on the home page only: other pages have their own sticky bars.
  const sticky = pathname === "/";
  const here = (path: string) => (pathname === path || pathname.startsWith(path + "/") ? "page" as const : undefined);

  return (
    <header className={`${sticky ? "sticky" : ""}${scrolled ? " scrolled" : ""}`}>
      <nav className={open ? "open" : ""}>
        <Link href="/" className="brand"><Logo size={30} /><span>AgriEngg</span></Link>
        <SiteSearch />
        <button className="menu-toggle" aria-expanded={open} aria-controls="site-links" onClick={() => setOpen(!open)}>
          <Icon name={open ? "close" : "menu"} size={20} /><span className="sr-only">Menu</span>
        </button>
        <div className="nav-links" id="site-links" onClick={(e) => (e.target as HTMLElement).closest("a") && setOpen(false)}>
          <Link href="/demo" className="nav-demo nav-main" aria-current={here("/demo")}><Icon name="gift" size={18} /> Free tests</Link>
          <Link href="/syllabus" className="nav-main" aria-current={here("/syllabus") ?? here("/exams")}><Icon name="book" size={16} /> Syllabus</Link>
          <Link href="/papers" className="nav-main" aria-current={here("/papers")}><Icon name="scroll" size={16} /> Previous papers</Link>
          <Link href="/mock-tests" className="nav-main" aria-current={here("/mock-tests")}><Icon name="file" size={16} /> Mock tests</Link>
          <Link href="/daily-quiz" className="nav-main" aria-current={here("/daily-quiz")}><Icon name="target" size={16} /> Daily quiz</Link>
          <Link href="/series" className="nav-main" aria-current={here("/series")}><Icon name="layers" size={16} /> Test series</Link>
          <AuthNav />
        </div>
      </nav>
    </header>
  );
}
