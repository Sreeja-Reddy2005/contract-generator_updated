"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, FilePlus2, XCircle } from "lucide-react";
import { DashboardGuard } from "@/components/DashboardGuard";
import { Card, EmptyState, ErrorState, Skeleton, StatusBadge, SuccessNotice } from "@/components/ui";
import { api } from "@/lib/api";
import type { AdminReview } from "@/types";

export default function AdminPage() {
  const [reviews, setReviews] = useState<AdminReview[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionId, setActionId] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadReviews = useCallback(async () => {
    setError("");
    try {
      const data = await api.listAdminReviews();
      setReviews(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reviews");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReviews();
  }, [loadReviews]);

  async function runAction(review: AdminReview, action: "approve" | "reject" | "convert") {
    setActionId(`${review.review_id}-${action}`);
    setError("");
    setSuccess("");
    try {
      if (action === "approve") {
        await api.approveReview(review.review_id, review.edited_clause || review.requirement_text);
        setSuccess("Review approved.");
      }
      if (action === "reject") {
        await api.rejectReview(review.review_id);
        setSuccess("Review rejected.");
      }
      if (action === "convert") {
        await api.convertReviewToPolicy(review.review_id);
        setSuccess("Review converted to an approved policy.");
      }
      await loadReviews();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setActionId("");
    }
  }

  return (
    <DashboardGuard
      role="admin"
      title="Pending Reviews"
      subtitle="Approve, reject, or convert custom requirements into reusable policy."
    >
      <div className="space-y-4">
        {error && <ErrorState message={error} />}
        {success && <SuccessNotice message={success} />}
        {loading && <Skeleton rows={5} />}
        {!loading && reviews.length === 0 && (
          <EmptyState title="No reviews found" description="Human review requests will appear here." />
        )}
        {!loading &&
          reviews.map((review) => (
            <Card key={review.review_id}>
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusBadge status={review.status} />
                    <span className="font-mono text-xs text-muted">Job {review.job_id}</span>
                  </div>
                  <h2 className="mt-4 text-sm font-semibold uppercase tracking-wide text-muted">
                    Requirement Text
                  </h2>
                  <p className="mt-2 text-sm leading-6 text-slate-800">{review.requirement_text}</p>
                  {review.edited_clause && (
                    <>
                      <h3 className="mt-4 text-sm font-semibold uppercase tracking-wide text-muted">
                        Edited Clause
                      </h3>
                      <p className="mt-2 text-sm leading-6 text-slate-800">{review.edited_clause}</p>
                    </>
                  )}
                </div>

                <div className="flex shrink-0 flex-wrap gap-2">
                  <button
                    onClick={() => runAction(review, "approve")}
                    disabled={Boolean(actionId)}
                    className="inline-flex items-center gap-2 rounded-md bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                  >
                    <CheckCircle2 size={16} />
                    {actionId === `${review.review_id}-approve` ? "Approving..." : "Approve"}
                  </button>
                  <button
                    onClick={() => runAction(review, "reject")}
                    disabled={Boolean(actionId)}
                    className="inline-flex items-center gap-2 rounded-md bg-red-600 px-3 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-60"
                  >
                    <XCircle size={16} />
                    {actionId === `${review.review_id}-reject` ? "Rejecting..." : "Reject"}
                  </button>
                  <button
                    onClick={() => runAction(review, "convert")}
                    disabled={Boolean(actionId)}
                    className="inline-flex items-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-60"
                  >
                    <FilePlus2 size={16} />
                    {actionId === `${review.review_id}-convert` ? "Converting..." : "Convert To Policy"}
                  </button>
                </div>
              </div>
            </Card>
          ))}
      </div>
    </DashboardGuard>
  );
}
