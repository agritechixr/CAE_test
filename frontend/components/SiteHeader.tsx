"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import AuthNav from "@/components/AuthNav";
import Icon from "@/components/Icon";
import Logo from "@/components/Logo";

/** Top bar. On phones the links fold into a menu button. */
export default function SiteHeader() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  useEffect(() => setOpen(false), [pathname]);
  const here = (path: string) => (pathname === path || pathname.startsWith(path + "/") ? "page" as const : undefined);

  return (
    <header>
      <nav className={open ? "open" : ""}>
        <Link href="/" className="brand"><Logo size={30} /><span>AgriEngg <span className="brand-sub">Mock Tests</span></span></Link>
        <button className="menu-toggle" aria-expanded={open} aria-controls="site-links" onClick={() => setOpen(!open)}>
          <Icon name={open ? "close" : "menu"} size={20} /><span className="sr-only">Menu</span>
        </button>
        <div className="nav-links" id="site-links" onClick={(e) => (e.target as HTMLElement).closest("a") && setOpen(false)}>
          <Link href="/demo" className="nav-demo" aria-current={here("/demo")}><Icon name="gift" size={18} /> Free tests</Link>
          <Link href="/syllabus" aria-current={here("/syllabus") ?? here("/exams")}>Syllabus</Link>
          <Link href="/papers" aria-current={here("/papers")}>Previous papers</Link>
          <Link href="/mock-tests" aria-current={here("/mock-tests")}>Mock tests</Link>
          <Link href="/daily-quiz" aria-current={here("/daily-quiz")}>Daily quiz</Link>
          <Link href="/series" aria-current={here("/series")}>Test series</Link>
          <AuthNav />
        </div>
      </nav>
    </header>
  );
}
