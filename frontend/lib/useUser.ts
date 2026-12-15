"use client";

import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ApiError, auth, type User } from "@/lib/auth";

/** Loads the logged-in user; sends them to /login if the session has ended. */
export function useRequireUser() {
  const [user, setUser] = useState<User | null>(null);
  const router = useRouter();
  const pathname = usePathname();

  const reload = useCallback(async () => {
    try {
      setUser(await auth.me());
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace(`/login?next=${encodeURIComponent(pathname)}`);
      }
    }
  }, [router, pathname]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { user, setUser, reload };
}
