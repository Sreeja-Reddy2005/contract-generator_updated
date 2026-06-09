"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { LockKeyhole } from "lucide-react";
import { api } from "@/lib/api";
import { getSession, setSession } from "@/utils/auth";
import { ErrorState } from "@/components/ui";
import { Field, TextInput } from "@/components/FormControls";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const session = getSession();
    if (session) router.replace(session.role === "admin" ? "/admin" : "/user");
  }, [router]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const response = await api.login({ username, password });
      setSession(response);
      router.replace(response.role === "admin" ? "/admin" : "/user");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <form onSubmit={submit} className="w-full max-w-md rounded-lg border border-line bg-white p-6 shadow-panel">
        <div className="mb-6 flex items-center gap-3">
          <div className="rounded-md bg-blue-50 p-2 text-brand">
            <LockKeyhole size={22} />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-ink">AI Corporate Contract Generator</h1>
            <p className="text-sm text-muted">Sign in to continue.</p>
          </div>
        </div>

        <div className="space-y-4">
          {error && <ErrorState message={error} />}
          <Field label="Username" required>
            <TextInput value={username} required onChange={(event) => setUsername(event.target.value)} />
          </Field>
          <Field label="Password" required>
            <TextInput
              type="password"
              value={password}
              required
              onChange={(event) => setPassword(event.target.value)}
            />
          </Field>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-md bg-brand px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Login"}
          </button>
        </div>
      </form>
    </main>
  );
}
