"use client";

/** A short "how it works" note on a visitor's first visit, until they close it or open the Help page. */
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const KEY = "agri:welcomed";
// Not while taking a test (full screen), not on admin pages, and not on the Help pages themselves.
const SKIP = [/^\/student\/test\//, /^\/admin/, /^\/help/, /^\/owner/];

export default function FirstVisit() {
  const pathname = usePathname();
  // Part of the page from the start (it does not push the page down later); once closed, the "welcomed" class set in
  // the layout hides it before the first paint.
  const [show, setShow] = useState(true);

  useEffect(() => {
    try { setShow(localStorage.getItem(KEY) !== "1"); } catch { /* storage blocked: keep it */ }
  }, []);

  const close = () => {
    try { localStorage.setItem(KEY, "1"); } catch { /* private mode: it simply shows again next time */ }
    setShow(false);
  };

  if (!show || SKIP.some((r) => r.test(pathname))) return null;
  return (
    <aside className="first-visit" aria-label="How this site works" data-nosnippet="">
      <p>
        <b>New here?</b> Open <b>Syllabus</b> or <b>Mock tests</b> in the menu, then choose your <b>exam</b> and your{" "}
        <b>paper</b>. Tests include previous-year papers, full mocks and chapter-wise tests.
      </p>
      <p className="first-visit-actions">
        <Link href="/help" className="button small" onClick={close}>How it works</Link>
        <Link href="/help/hi" onClick={close} lang="hi">हिंदी में देखें</Link>
        <button type="button" className="link" onClick={close}>Got it</button>
      </p>
      <button type="button" className="first-visit-x" aria-label="Close" onClick={close}>×</button>
    </aside>
  );
}
