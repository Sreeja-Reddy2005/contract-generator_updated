"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FilePlus2, Files, LogOut, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";
import type { Role } from "@/types";

interface NavItem {
  href: string;
  label: string;
  icon: ReactNode;
}

const navByRole: Record<Role, NavItem[]> = {
  user: [
    { href: "/user", label: "Generate Contract", icon: <FilePlus2 size={18} /> },
    { href: "/user/requests", label: "My Requests", icon: <Files size={18} /> },
  ],
  admin: [
    { href: "/admin", label: "Pending Reviews", icon: <ShieldCheck size={18} /> },
    { href: "/admin/policies", label: "Approved Policies", icon: <Files size={18} /> },
  ],
};

export function AppShell({
  role,
  title,
  subtitle,
  children,
  onLogout,
}: {
  role: Role;
  title: string;
  subtitle?: string;
  children: ReactNode;
  onLogout: () => void;
}) {
  const pathname = usePathname();
  const nav = navByRole[role];

  return (
    <div className="min-h-screen bg-slate-100 text-ink">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-72 border-r border-line bg-white lg:block">
        <div className="flex h-16 items-center border-b border-line px-6">
          <div>
            <div className="text-sm font-semibold uppercase tracking-wide text-brand">Contract AI</div>
            <div className="text-xs text-muted">Corporate generator</div>
          </div>
        </div>
        <nav className="space-y-1 p-4">
          {nav.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium ${
                  active ? "bg-blue-50 text-brand" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                {item.icon}
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="absolute bottom-0 w-full border-t border-line p-4">
          <button
            onClick={onLogout}
            className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </aside>

      <div className="lg:pl-72">
        <header className="sticky top-0 z-10 border-b border-line bg-white/95 backdrop-blur">
          <div className="flex min-h-16 flex-col justify-center gap-1 px-4 py-3 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between gap-4">
              <div>
                <h1 className="text-xl font-semibold text-ink">{title}</h1>
                {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
              </div>
              <button
                onClick={onLogout}
                className="inline-flex items-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 lg:hidden"
              >
                <LogOut size={16} />
                Logout
              </button>
            </div>
            <nav className="flex gap-2 overflow-x-auto pt-2 lg:hidden">
              {nav.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex shrink-0 items-center gap-2 rounded-md px-3 py-2 text-sm font-medium ${
                    pathname === item.href ? "bg-blue-50 text-brand" : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {item.icon}
                  {item.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <main className="px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
