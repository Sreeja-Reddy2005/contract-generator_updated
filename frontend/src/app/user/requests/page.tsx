"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { DashboardGuard } from "@/components/DashboardGuard";
import { EmptyState } from "@/components/ui";

export default function UserRequestsPage() {
  const [jobId, setJobId] = useState<string | null>(null);

  useEffect(() => {
    setJobId(localStorage.getItem("last_job_id"));
  }, []);

  return (
    <DashboardGuard role="user" title="My Requests" subtitle="Open your latest generated contract request.">
      {jobId ? (
        <div className="rounded-lg border border-line bg-white p-5 shadow-panel">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-medium text-muted">Latest request</p>
              <h2 className="mt-1 font-mono text-lg font-semibold text-ink">{jobId}</h2>
            </div>
            <Link
              href={`/user/requests/${jobId}`}
              className="rounded-md bg-brand px-4 py-2 text-center text-sm font-semibold text-white hover:bg-blue-700"
            >
              View Details
            </Link>
          </div>
        </div>
      ) : (
        <EmptyState
          title="No contract requests yet"
          description="Generate a contract first; the latest job will appear here."
        />
      )}
    </DashboardGuard>
  );
}
