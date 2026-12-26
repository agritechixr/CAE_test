"use client";

import { useEffect, useState } from "react";
import { AUTH_CHANGED, auth } from "@/lib/auth";
import { tests, type TestCard } from "@/lib/tests";

/** What the public pages know about the visitor: nothing (logged out), or their tests and chosen exams. */
export type Mine = {
  loggedIn: boolean;
  cards: Map<string, TestCard>;
  exams: string[];
  primary: string | null;
  /** The paper page the student keeps as theirs, saved on the account. */
  home: { path: string; label: string } | null;
};

const NOBODY: Mine = { loggedIn: false, cards: new Map(), exams: [], primary: null, home: null };
let cache: Promise<Mine> | null = null;

function load(): Promise<Mine> {
  cache ??= auth.me()
    .then(async (user) => {
      if (!user) return NOBODY;
      const [cards, exams] = await Promise.all([
        tests.listAll().catch(() => [] as TestCard[]),
        auth.myExams().catch(() => ({ primary_exam: null, examinations: [] })),
      ]);
      return {
        loggedIn: true,
        cards: new Map(cards.map((c) => [c.slug, c])),
        exams: exams.examinations.map((e) => e.code),
        primary: exams.primary_exam,
        home: user.home_path && user.home_label ? { path: user.home_path, label: user.home_label } : null,
      };
    })
    .catch(() => NOBODY);
  return cache;
}

/** The visitor's own view, shared by every component on the page (one request). Null while loading. */
export function useMine(): Mine | null {
  const [mine, setMine] = useState<Mine | null>(null);
  useEffect(() => {
    let live = true;
    const refresh = () => load().then((m) => live && setMine(m));
    const reset = () => { cache = null; refresh(); };
    refresh();
    window.addEventListener(AUTH_CHANGED, reset);
    return () => { live = false; window.removeEventListener(AUTH_CHANGED, reset); };
  }, []);
  return mine;
}
