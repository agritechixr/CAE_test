"use client";

import { createContext, type ReactNode, useContext } from "react";

/** Free for the first students: the places left, known on every page (set by the root layout), null once taken.
 *  While it is on, no page shows a price or "Locked": everything opens free at sign-up. */
export type FreeOffer = { total: number; left: number };

const Ctx = createContext<FreeOffer | null>(null);

export function FreeOfferProvider({ value, children }: { value: FreeOffer | null; children: ReactNode }) {
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useFreeOffer = () => useContext(Ctx);

export const FREE_LABEL = "Free: sign up to open";

/** Where a closed test or pack opens while the offer is on: sign-up, or the pack page's "Get it free" button for
 *  someone already logged in (a login from before the offer). `back` is opened after signing up. */
export const freeHref = (loggedIn: boolean | undefined, packSlug: string | undefined, back: string) =>
  loggedIn && packSlug ? `/series/${packSlug}` : `/signup?next=${encodeURIComponent(back)}`;
