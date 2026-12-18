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
};

const NOBODY: Mine = { loggedIn: false, cards: new Map(), exams: [], primary: null };
let cache: Promise<Mine> | null = null;

function load(): Promise<Mine> {
  cache ??= auth.me()
    .then(async (user) => {
      if (!user) return NOBODY;
      const [cards, exams] = await Promise.all([
        tests.list().catch(() => [] as TestCard[]),
        auth.myExams().catch(() => ({ primary_exam: null, examinations: [] })),
      ]);
      return {
        loggedIn: true,
        cards: new Map(cards.map((c) => [c.slug, c])),
        exams: exams.examinations.map((e) => e.code),
        primary: exams.primary_exam,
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
