// Sends visitors without a login cookie to /login before they reach the
// student or admin area. The API still checks every request (including roles):
// this only saves a round trip and remembers where they were going.
import { NextResponse, type NextRequest } from "next/server";

export function middleware(req: NextRequest) {
  if (!req.cookies.get("session")) {
    const url = req.nextUrl.clone();
    url.pathname = "/login";
    url.search = `?next=${encodeURIComponent(req.nextUrl.pathname)}`;
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = { matcher: ["/student/:path*", "/admin/:path*"] };
