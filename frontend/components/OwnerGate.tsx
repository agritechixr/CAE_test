"use client";

import { auth } from "@/lib/auth";
import Icon from "@/components/Icon";

/** Shown when the API refuses the owner pages: explains how to get in. */
export default function OwnerGate({ message }: { message: string }) {
  async function relogin() {
    await auth.logout().catch(() => {});
    window.location.href = "/login?next=/admin/overview";
  }
  return (
    <div className="card owner-gate">
      <h2><Icon name="lock" size={22} /> Owner only</h2>
      <p>{message}</p>
      <p className="muted small">These pages open only for the site owner&apos;s email address, after logging in with
        that email and the one-time code sent to it. For safety the owner login lasts 12 hours.</p>
      <button className="button" type="button" onClick={relogin}>Log out and log in with the owner email</button>
    </div>
  );
}
