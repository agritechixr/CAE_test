/** The public address of the site, for links that leave the page (sitemap, search results, sharing). */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://agriengg-tests.in").replace(/\/$/, "");
export const SITE_NAME = "AgriEngg Mock Tests";
export const TELEGRAM_URL = "https://t.me/agriengg_test";
export const INSTAGRAM_URL = "https://www.instagram.com/agrienggtest/";

/** The exam year students are preparing for, for page titles: this year until February, then next year. */
export function examYear(now = new Date()): number {
  return now.getMonth() >= 2 ? now.getFullYear() + 1 : now.getFullYear();
}
