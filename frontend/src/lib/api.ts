const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

function authHeaders(): Record<string, string> {
  const headers: Record<string, string> = {};
  if (typeof window === "undefined") return headers;
  const userId = localStorage.getItem("user_id");
  if (userId) headers.Authorization = `Bearer ${userId}`;
  return headers;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    ...authHeaders(),
    ...(options.headers as Record<string, string>),
  };

  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message
          ? `${detail.message}${detail.missing_placeholders?.length ? `: ${detail.missing_placeholders.join(", ")}` : ""}`
          : "Request failed";
    throw new ApiError(message, res.status);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  login: (body: { username: string; password: string }) =>
    request<import("@/types").LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listDocumentTypes: () =>
    request<{ document_types: import("@/types").DocumentTypeMetadata[]; total: number }>(
      "/documents/types",
    ),

  ingest: (_token: string | null, formData: FormData) =>
    request<{
      document_type_id: string;
      clauses_extracted: number;
      placeholders_detected: string[];
      message: string;
    }>("/ingest", { method: "POST", body: formData }),

  getTemplates: (_token?: string | null) =>
    request<{ templates: { id: string; label: string }[] }>("/catalog/templates"),

  getSchema: (documentTypeId: string) =>
    request<import("@/types").DynamicSchemaResponse>(
      `/documents/types/${encodeURIComponent(documentTypeId)}/schema`,
    ),

  generate: (body: import("@/types").GenerateContractRequest) =>
    request<import("@/types").GenerateContractResponse>("/contracts/generate", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getJob: (jobId: string) =>
    request<import("@/types").JobStatusResponse>(
      `/contracts/jobs/${encodeURIComponent(jobId)}`,
    ),

  listAdminReviews: () =>
    request<import("@/types").AdminReview[]>("/admin/reviews"),

  approveReview: (reviewId: string, editedClause: string) =>
    request<{ message: string }>(`/admin/reviews/${encodeURIComponent(reviewId)}/approve`, {
      method: "POST",
      body: JSON.stringify({ edited_clause: editedClause }),
    }),

  rejectReview: (reviewId: string) =>
    request<{ message: string }>(`/admin/reviews/${encodeURIComponent(reviewId)}/reject`, {
      method: "POST",
    }),

  convertReviewToPolicy: (reviewId: string) =>
    request<{ message: string }>(
      `/admin/reviews/${encodeURIComponent(reviewId)}/convert-policy`,
      { method: "POST" },
    ),

  listApprovedPolicies: async () => {
    const reviews = await request<import("@/types").AdminReview[]>("/admin/reviews");
    return reviews
      .filter((review) => review.status === "approved" || review.decision === "convert_to_policy")
      .map((review) => ({
        policy_id: review.review_id,
        requirement_text: review.requirement_text,
        approved_clause: review.edited_clause || review.requirement_text,
        category: "human_review",
        approved_by: review.reviewed_by || "admin",
        approved_at: review.created_at || undefined,
      }));
  },

  export: (body: { job_id: string; format: string }) =>
    request<{ job_id: string; format: string; download_url: string; filename: string }>(
      "/contracts/export",
      { method: "POST", body: JSON.stringify(body) },
    ),

  downloadUrl: (jobId: string, format = "docx") =>
    `${API_BASE}/contracts/download/${encodeURIComponent(jobId)}?format=${encodeURIComponent(format)}`,
};
