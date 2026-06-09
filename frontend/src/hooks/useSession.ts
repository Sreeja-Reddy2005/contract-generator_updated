"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Role } from "@/types";
import { clearSession, getSession, Session } from "@/utils/auth";

export function useSession(requiredRole?: Role) {
  const router = useRouter();
  const [session, setSessionState] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const current = getSession();
    setSessionState(current);
    setReady(true);

    if (!current) {
      router.replace("/login");
      return;
    }

    if (requiredRole && current.role !== requiredRole) {
      router.replace(current.role === "admin" ? "/admin" : "/user");
    }
  }, [requiredRole, router]);

  const logout = useCallback(() => {
    clearSession();
    router.replace("/login");
  }, [router]);

  return { session, ready, logout };
}
