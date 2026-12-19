import type { Metadata } from "next";
import { api } from "@/lib/api";
import { SITE_URL } from "@/lib/site";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const pack = (await api.packs().catch(() => [])).find((p) => p.slug === slug);
  if (!pack) return { title: "Test pack" };
  const c = pack.contents ?? {};
  const parts = [c.full_length && `${c.full_length} full-length mocks`, c.previous_year && `${c.previous_year} previous-year papers`,
    c.chapter && `${c.chapter} chapter tests`].filter(Boolean).join(", ");
  const description = `${pack.title} for ${pack.exam_name}: ${parts || `${pack.test_count} tests`}, with answers, explanations, `
    + `rank and percentile. Valid for ${Math.round(pack.validity_days / 30)} months.`;
  return {
    title: pack.title,
    description,
    alternates: { canonical: `${SITE_URL}/series/${slug}` },
    openGraph: { title: pack.title, description, url: `${SITE_URL}/series/${slug}`, type: "website" },
  };
}

export default function SeriesLayout({ children }: { children: React.ReactNode }) {
  return children;
}
