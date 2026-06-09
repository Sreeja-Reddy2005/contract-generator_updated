"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Download, RotateCcw, XCircle } from "lucide-react";
import { DashboardGuard } from "@/components/DashboardGuard";
import { Card, ConfirmModal, ErrorState, Skeleton, StatusBadge, SuccessNotice } from "@/components/ui";
import { api } from "@/lib/api";
import type { JobStatusResponse } from "@/types";

function escapeHtml(value: string) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function saveForResubmit(job: JobStatusResponse) {
  const requirements = String(job.form_data?.requirements_text || "");
  const values = { ...job.form_data };
  delete values.requirements_text;
  delete values.basic_details;
  localStorage.setItem(
    "draft_contract_form",
    JSON.stringify({
      documentTypeId: job.document_type_id,
      values,
      requirements,
    }),
  );
}

export default function RequestDetailsPage() {
  const params = useParams<{ job_id: string }>();
  const router = useRouter();
  const jobId = params.job_id;
  const [job, setJob] = useState<JobStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [showRejectModal, setShowRejectModal] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setInterval> | null = null;

    async function load() {
      try {
        const next = await api.getJob(jobId);
        if (cancelled) return;
        setJob(next);
        setError("");
        setLoading(false);
        if (next.status !== "pending_review" && timer) {
          clearInterval(timer);
          timer = null;
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load request");
          setLoading(false);
        }
      }
    }

    load();
    timer = setInterval(load, 5000);

    return () => {
      cancelled = true;
      if (timer) clearInterval(timer);
    };
  }, [jobId]);

  const statusContent = useMemo(() => {
    if (!job) return null;
    if (job.status === "pending_review") {
      return (
        <div className="rounded-md border border-amber-200 bg-amber-50 p-4 text-amber-800">
          <h3 className="font-semibold">Waiting For Admin Approval</h3>
          <p className="mt-1 text-sm">
            Your contract contains custom requirements that require administrator approval.
          </p>
        </div>
      );
    }
    if (job.status === "approved" || job.status === "exported") {
      return <SuccessNotice message="Approved By Admin" />;
    }
    if (job.status === "rejected") {
      return <ErrorState message="Contract Rejected" />;
    }
    return null;
  }, [job]);

  async function downloadContract() {
    if (!job) return;
    setDownloading(true);
    setError("");
    try {
      const draftText = job.draft_text?.trim();
      if (!draftText) throw new Error("No generated draft is available to download");

      const html = `<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Contract ${escapeHtml(job.job_id)}</title>
    <style>
      body { font-family: Arial, sans-serif; font-size: 12pt; line-height: 1.5; }
      h1 { font-size: 16pt; margin-bottom: 18pt; }
      pre { white-space: pre-wrap; font-family: Arial, sans-serif; }
    </style>
  </head>
  <body>
    <h1>Generated Contract Draft</h1>
    <pre>${escapeHtml(draftText)}</pre>
  </body>
</html>`;
      const blob = new Blob([html], { type: "application/msword;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `contract-${job.job_id}.doc`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed");
    } finally {
      setDownloading(false);
    }
  }

  function reviewAndResubmit() {
    if (job) saveForResubmit(job);
    router.push("/user");
  }

  function confirmUserReject() {
    if (job) saveForResubmit(job);
    setShowRejectModal(false);
    router.push("/user");
  }

  return (
    <DashboardGuard role="user" title="Request Details" subtitle="Status updates poll every 5 seconds during review.">
      {loading && <Skeleton rows={5} />}
      {error && <ErrorState message={error} />}
      {job && (
        <div className="space-y-6">
          <Card>
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <p className="text-sm font-medium text-muted">Job ID</p>
                <h2 className="mt-1 font-mono text-lg font-semibold text-ink">{job.job_id}</h2>
              </div>
              <StatusBadge status={job.status} />
            </div>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-muted">Current Status</p>
                <p className="mt-1 text-sm text-slate-700">{job.status}</p>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-muted">Human Review Status</p>
                <p className="mt-1 text-sm text-slate-700">{job.status}</p>
              </div>
            </div>
          </Card>

          {statusContent}
      {job.status === "pending_review" && (
            <Card>
              <div className="text-center py-10">
                <h2 className="text-xl font-semibold">
                  Waiting For Admin Approval
                </h2>

                <p className="mt-3 text-slate-600">
                  Your custom requirements are currently under review.
                </p>

                <p className="text-slate-600">
                  The contract will be generated only after all review decisions are completed.
                </p>
              </div>
            </Card>
          )}

          {(job.status === "approved" || job.status === "exported") && (
            <Card>
              <div className="mb-4">
                <h2 className="text-lg font-semibold">FINAL CONTRACT</h2>
                <p className="mt-1 text-sm text-muted">
                  The backend returned the latest approved contract. Additional approved requirements are already included.
                </p>
              </div>
              <pre className="max-h-[620px] overflow-auto rounded-md border border-line bg-slate-50 p-4 text-sm leading-6 text-slate-800">
                {job.draft_text || "No approved contract text returned yet."}
              </pre>
              <h3 className="mt-5 text-sm font-semibold uppercase tracking-wide text-muted">
                ADDITIONAL APPROVED REQUIREMENTS
              </h3>
              <p className="mt-2 text-sm text-slate-700">
                All approved clauses are included in the final contract text returned by the backend.
              </p>
              <div className="mt-5 flex flex-wrap gap-3">
                <button
                  onClick={downloadContract}
                  disabled={downloading}
                  className="inline-flex items-center gap-2 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
                >
                  <Download size={16} />
                  {downloading ? "Downloading..." : "Download Contract"}
                </button>
                <button
                  onClick={() => setShowRejectModal(true)}
                  className="inline-flex items-center gap-2 rounded-md border border-red-200 bg-white px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50"
                >
                  <XCircle size={16} />
                  Reject Contract
                </button>
              </div>
            </Card>
          )}

          {job.status === "rejected" && (
            <Card>
              <h2 className="text-lg font-semibold">Generated Draft</h2>
              <pre className="mt-4 max-h-[560px] overflow-auto rounded-md border border-line bg-slate-50 p-4 text-sm leading-6 text-slate-800">
                {job.draft_text || "Draft is not available yet."}
              </pre>
              {job.status === "rejected" && (
                <button
                  onClick={reviewAndResubmit}
                  className="mt-5 inline-flex items-center gap-2 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
                >
                  <RotateCcw size={16} />
                  Review And Resubmit
                </button>
              )}
              {job.draft_text && job.status !== "rejected" && (
                <button
                  onClick={downloadContract}
                  disabled={downloading}
                  className="mt-5 inline-flex items-center gap-2 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
                >
                  <Download size={16} />
                  {downloading ? "Downloading..." : "Download Draft"}
                </button>
              )}
            </Card>
          )}
        </div>
      )}

      {showRejectModal && (
        <ConfirmModal
          title="Reject approved contract?"
          message="This returns you to the Generate Contract page with the previous data pre-filled so you can modify and resubmit."
          confirmText="Reject Contract"
          onCancel={() => setShowRejectModal(false)}
          onConfirm={confirmUserReject}
        />
      )}
    </DashboardGuard>
  );
}
