"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import ReadyMessage from "@/components/ReadyMessage";
import { ApiError, auth, type AdminUser, type Role } from "@/lib/auth";
import { useRequireUser } from "@/lib/useUser";

function when(iso: string) {
  return iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "—";
}

const ROLE_BUTTON: Record<Role, string> = { student: "Make student", tester: "Make tester", admin: "Make admin" };
const ROLE_ASK: Record<Role, (name: string) => string> = {
  student: (n) => `Make ${n} a student? Tests outside their packs lock again.`,
  tester: (n) => `Make ${n} a tester? They can open every test free, to check it, but not the admin pages.`,
  admin: (n) => `Give ${n} admin access? They can change questions, tests, users and payments.`,
};

export default function AdminPage() {
  const { user } = useRequireUser();
  const router = useRouter();
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [q, setQ] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (query: string) => {
    try {
      setUsers(await auth.adminUsers(query));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load users.");
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    if (user.role !== "admin") router.replace("/student");
    else load("");
  }, [user, router, load]);

  async function change(target: AdminUser, changes: { is_active?: boolean; role?: Role }, confirmText: string) {
    if (!window.confirm(confirmText)) return;
    setError(null);
    try {
      const updated = await auth.adminUpdateUser(target.id, changes);
      setUsers((list) => list?.map((u) => (u.id === updated.id ? updated : u)) ?? null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update the user.");
    }
  }

  if (!user || user.role !== "admin") return <p className="muted">Loading…</p>;

  return (
    <>
      <h1>Admin · Users</h1>
      <form className="row search" onSubmit={(e) => { e.preventDefault(); load(q); }}>
        <input placeholder="Search name, email or phone" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="button small">Search</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      {!users ? <p className="muted">Loading…</p> : users.length === 0 ? <p className="muted">No users found.</p> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th><th>Contact</th><th>Role</th><th>Status</th><th>Exams</th><th>Joined</th><th>Last visit</th><th></th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const self = u.id === user.id;
                return (
                  <tr key={u.id}>
                    <td>{u.name}{self && <span className="muted"> (you)</span>}</td>
                    <td>
                      <ReadyMessage to={{ name: u.name, email: u.email, phone: u.phone, email_verified: u.email_verified }} label={u.email} className="link" /> {u.email_verified ? "✓" : <span className="muted">(unverified)</span>}<br />
                      {u.phone} {u.phone_verified ? "✓" : <span className="muted">(unverified)</span>}
                    </td>
                    <td>{u.role === "tester" ? <span className="badge ok">tester</span> : u.role}</td>
                    <td>{u.is_active ? "Active" : <span className="error">Disabled</span>}</td>
                    <td>{u.exam_codes.join(", ") || "—"}</td>
                    <td>{when(u.created_at)}</td>
                    <td>{when(u.last_seen_at)}<br /><span className="muted small">login: {when(u.last_login_at)}</span></td>
                    <td className="actions">
                      {!self && (
                        <>
                          <button className="link" onClick={() => change(u, { is_active: !u.is_active },
                            u.is_active ? `Disable ${u.name}? They will be logged out.` : `Enable ${u.name}?`)}>
                            {u.is_active ? "Disable" : "Enable"}
                          </button>
                          {(["student", "tester", "admin"] as const).filter((r) => r !== u.role).map((r) => (
                            <button key={r} className="link" onClick={() => change(u, { role: r }, ROLE_ASK[r](u.name))}>
                              {ROLE_BUTTON[r]}
                            </button>
                          ))}
                        </>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
