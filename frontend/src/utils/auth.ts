import type { Role } from "@/types";

export interface Session {
  user_id: string;
  username?: string;
  role: Role;
}

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  const user_id = localStorage.getItem("user_id");
  const role = localStorage.getItem("role") as Role | null;
  const username = localStorage.getItem("username") || undefined;
  if (!user_id || !role) return null;
  return { user_id, username, role };
}

export function setSession(session: Session) {
  localStorage.setItem("user_id", session.user_id);
  localStorage.setItem("role", session.role);
  if (session.username) localStorage.setItem("username", session.username);
}

export function clearSession() {
  localStorage.removeItem("user_id");
  localStorage.removeItem("role");
  localStorage.removeItem("username");
  localStorage.removeItem("draft_contract_form");
}
