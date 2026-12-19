import AdminOnly from "@/components/AdminOnly";

type Stat = { value: number; label: string };

/** Content counts on the home page: shown to admins only (students do not need them). */
export default function AdminStats({ stats }: { stats: Stat[] }) {
  return (
    <AdminOnly>
      <div className="hero-stats" aria-label="Content on the site (admin only)">
        {stats.map((s) => (
          <div key={s.label}><b>{s.value.toLocaleString("en-IN")}</b><span>{s.label}</span></div>
        ))}
        <p className="hint hero-stats-note">Visible to admins only.</p>
      </div>
    </AdminOnly>
  );
}
