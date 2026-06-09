"use client";

import { useEffect, useState } from "react";
import { DashboardGuard } from "@/components/DashboardGuard";
import { Card, EmptyState, ErrorState, Skeleton } from "@/components/ui";
import { api } from "@/lib/api";
import type { ApprovedPolicy } from "@/types";

export default function ApprovedPoliciesPage() {
  const [policies, setPolicies] = useState<ApprovedPolicy[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listApprovedPolicies()
      .then(setPolicies)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardGuard role="admin" title="Approved Policies" subtitle="Reusable approved clauses created from reviews.">
      <div className="space-y-4">
        {loading && <Skeleton rows={4} />}
        {error && <ErrorState message={error} />}
        {!loading && !error && policies.length === 0 && (
          <EmptyState title="No approved policies" description="Converted review policies will appear here." />
        )}
        {!loading &&
          policies.map((policy) => (
            <Card key={policy.policy_id}>
              <div className="grid gap-5 lg:grid-cols-2">
                <div>
                  <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">Requirement Text</h2>
                  <p className="mt-2 text-sm leading-6 text-slate-800">{policy.requirement_text}</p>
                </div>
                <div>
                  <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">Approved Clause</h2>
                  <p className="mt-2 text-sm leading-6 text-slate-800">{policy.approved_clause}</p>
                </div>
              </div>
            </Card>
          ))}
      </div>
    </DashboardGuard>
  );
}
