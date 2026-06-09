"use client";

import type { ReactNode } from "react";
import type { Role } from "@/types";
import { AppShell } from "@/components/AppShell";
import { Skeleton } from "@/components/ui";
import { useSession } from "@/hooks/useSession";

export function DashboardGuard({
  role,
  title,
  subtitle,
  children,
}: {
  role: Role;
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  const { ready, session, logout } = useSession(role);

  if (!ready || !session || session.role !== role) {
    return (
      <div className="min-h-screen bg-slate-100 p-6">
        <Skeleton rows={5} />
      </div>
    );
  }

  return (
    <AppShell role={role} title={title} subtitle={subtitle} onLogout={logout}>
      {children}
    </AppShell>
  );
}
