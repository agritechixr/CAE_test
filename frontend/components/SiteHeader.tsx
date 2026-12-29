"use client";

/**
 * Site navigation as a left sidebar (like a chat app): logo, search and a collapse button at the top, the main
 * pages, the drop-downs Exams (the student's own first) and More (closed at first, one open at a time), and the account links at the bottom.
 * Desktop: fixed on the left; collapsed it becomes a slim icon rail (remembered on this device).
 * Phones and tablets: a slim top bar with menu, logo and search; the menu slides the same sidebar in.
 * Hidden on the exam screen, which covers the whole window.
 */
import Link from "next/link";
import { usePathname } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";
import AuthNav from "@/components/AuthNav";
import Icon, { type IconName } from "@/components/Icon";
import { InstallButton } from "@/components/InstallApp";
import Logo from "@/components/Logo";
import SiteSearch, { openSearch } from "@/components/SiteSearch";
import { useMine } from "@/lib/mine";

const MAIN: { href: string; label: string; icon: IconName; extra?: string }[] = [
  { href: "/", label: "Home", icon: "home" },
  { href: "/demo", label: "Free tests", icon: "gift", extra: "side-free" },
  { href: "/syllabus", label: "Syllabus", icon: "book" },
  { href: "/exam-info", label: "Exam info", icon: "info" },
  { href: "/mock-tests", label: "Mock tests", icon: "file" },
  { href: "/daily-quiz", label: "Daily quiz", icon: "target" },
  { href: "/series", label: "Test series", icon: "layers" },
];

const EXAMS: [string, string][] = [
  ["GATE_AG", "GATE AG"], ["ICAR_PG", "ICAR PG"], ["ICAR_T3_T4", "ICAR T-3/T-4"], ["CWC_MT_TECH", "CWC AM (Technical)"],
  ["BPSC_AE", "BPSC AE"], ["RPSC_AE", "RPSC AAE"], ["UPPSC_AE", "UPPSC AE"],
  ["UPSSSC_JE_AG", "UPSSSC JE"], ["MPESB_G3_AE", "MPESB Sub Engineer"], ["NSC_DT_AE", "NSC Diploma Trainee"],
  ["OICL_AO_AG", "OICL AO Agriculture"],
];

const MORE: { href: string; label: string; icon: IconName }[] = [
  { href: "/guides", label: "Preparation guides", icon: "award" },
  { href: "/notices", label: "Exam notifications", icon: "megaphone" },
  { href: "/current-affairs", label: "Current affairs", icon: "scroll" },
  { href: "/research", label: "Research papers", icon: "flask" },
  { href: "/help", label: "Help: how it works", icon: "pin" },
  { href: "/about", label: "About us", icon: "user" },
  { href: "/contact", label: "Contact", icon: "mail" },
];

const COLLAPSED = "sidebar-collapsed";

export default function SiteHeader() {
  const pathname = usePathname();
  const mine = useMine();
  const [open, setOpen] = useState(false); // phones: the drawer
  const [collapsed, setCollapsed] = useState(false); // desktop: icon rail
  const [group, setGroup] = useState<"exams" | "more" | null>(null); // the open drop-down
  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => setCollapsed(document.documentElement.classList.contains(COLLAPSED)), []);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  function toggle() {
    const next = !collapsed;
    setCollapsed(next);
    document.documentElement.classList.toggle(COLLAPSED, next);
    localStorage.setItem(COLLAPSED, next ? "1" : "0");
  }

  if (pathname.startsWith("/student/test/")) return null;
  const here = (path: string) =>
    (path === "/" ? pathname === "/" : pathname === path || pathname.startsWith(path + "/")) ? "page" as const : undefined;
  const own = new Set(mine?.exams ?? []);
  const exams = [...EXAMS].sort((a, b) => Number(own.has(b[0])) - Number(own.has(a[0])));
  const examHere = (code: string) => (pathname.includes(`/${code}`) ? "page" as const : undefined);

  /** A drop-down of the menu. On the icon rail, its icon opens the sidebar with this drop-down open. */
  const dropDown = (id: "exams" | "more", label: string, icon: IconName, inside: boolean, links: ReactNode) => (
    <>
      <button type="button" className={`side-link side-drop${inside && group !== id ? " here" : ""}`} aria-expanded={group === id}
              aria-controls={`side-${id}`} title={label}
              onClick={() => {
                const rail = collapsed && window.matchMedia("(min-width: 1000px)").matches;
                if (rail) toggle();
                setGroup(group === id && !rail ? null : id);
              }}>
        <Icon name={icon} size={18} /><span>{label}</span><Icon name="chevron" size={16} className="side-chevron" />
      </button>
      <div id={`side-${id}`} className="side-group" hidden={group !== id}>{links}</div>
    </>
  );

  return (
    <>
      <div className="topbar">
        <button type="button" className="icon-button" aria-expanded={open} aria-controls="sidebar" onClick={() => { setGroup(null); setOpen(true); }}>
          <Icon name="menu" size={20} /><span className="sr-only">Menu</span>
        </button>
        <Link href="/" className="brand"><Logo size={28} /><span>AgriEngg</span></Link>
        <InstallButton bar />
        <button type="button" className="icon-button" onClick={openSearch} title="Search"><Icon name="search" size={19} /><span className="sr-only">Search</span></button>
      </div>
      {open && <div className="sidebar-backdrop" onClick={() => setOpen(false)} />}

      <aside id="sidebar" className={`sidebar${open ? " open" : ""}`} aria-label="Site menu"
             onClick={(e) => (e.target as HTMLElement).closest("a") && setOpen(false)}>
        <div className="side-top">
          <Link href="/" className="brand" title="AgriEngg home"><Logo size={28} /><span>AgriEngg</span></Link>
          <button type="button" className="icon-button side-search" onClick={openSearch} title="Search (press / )">
            <Icon name="search" size={19} /><span className="sr-only">Search</span>
          </button>
          <button type="button" className="icon-button side-collapse" onClick={toggle} aria-pressed={collapsed}
                  title={collapsed ? "Open the sidebar" : "Close the sidebar"}>
            <Icon name="panel" size={19} /><span className="sr-only">{collapsed ? "Open the sidebar" : "Close the sidebar"}</span>
          </button>
          <button type="button" className="icon-button side-close" onClick={() => setOpen(false)} title="Close the menu">
            <Icon name="close" size={19} /><span className="sr-only">Close the menu</span>
          </button>
        </div>

        <nav className="side-scroll">
          <button type="button" className="side-link side-search-row" onClick={openSearch} title="Search">
            <Icon name="search" size={18} /><span>Search</span><kbd>/</kbd>
          </button>
          {MAIN.map((m) => (
            <Link key={m.href} href={m.href} className={`side-link ${m.extra ?? ""}`} aria-current={here(m.href)} title={m.label}>
              <Icon name={m.icon} size={18} /><span>{m.label}</span>
            </Link>
          ))}

          {dropDown("exams", "Exams", "folder", exams.some(([code]) => examHere(code)), exams.map(([code, name]) => (
            <Link key={code} href={`/mock-tests/${code}`} className="side-link" aria-current={examHere(code)} title={name}>
              <span>{name}</span>{own.has(code) && <i className="side-dot" title="Your exam" />}
            </Link>
          )))}

          {dropDown("more", "More", "menu", MORE.some((m) => here(m.href)), MORE.map((m) => (
            <Link key={m.href} href={m.href} className="side-link" aria-current={here(m.href)} title={m.label}>
              <Icon name={m.icon} size={18} /><span>{m.label}</span>
            </Link>
          )))}
        </nav>

        <div className="side-account"><InstallButton /><AuthNav side /></div>
      </aside>
      <SiteSearch />
    </>
  );
}
