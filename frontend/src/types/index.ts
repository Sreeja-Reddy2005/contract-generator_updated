export type Role = "admin" | "user";

export type WorkflowStatus =
  | "initialized"
  | "retrieved"
  | "drafted"
  | "validated"
  | "failed_validation"
  | "pending_review"
  | "approved"
  | "rejected"
  | "exported"
  | "failed";

export interface LoginResponse {
  user_id: string;
  username: string;
  role: Role;
}

export interface PlaceholderField {
  name: string;
  label?: string;
  field_type: string;
  required: boolean;
  default_value?: string;
  description?: string;
}

export interface DocumentTypeMetadata {
  document_type_id: string;
  display_name: string;
  description?: string;
  category?: string;
  placeholders: PlaceholderField[];
  clause_count: number;
  metadata?: Record<string, unknown>;
}

export interface ClauseRecord {
  clause_id: string;
  document_type_id: string;
  section_title?: string;
  content: string;
  placeholders: string[];
  order_index: number;
}

export interface GenerateContractRequest {
  document_type_id?: string;
  form_data: Record<string, unknown>;
  requirements_text?: string;
  metadata?: Record<string, unknown>;
}

export interface GenerateContractResponse {
  job_id: string;
  status: WorkflowStatus;
  document_type_id: string;
  draft_text?: string;
  retrieved_clauses: ClauseRecord[];
  drafting_plan?: Record<string, unknown>;
  assembly_report?: Record<string, unknown>;
  retrieval_report?: Record<string, unknown>;
  validation_report?: Record<string, unknown>;
  placeholders_filled: Record<string, string>;
  placeholders_missing: string[];
  requires_review: boolean;
}

export interface JobStatusResponse {
  job_id: string;
  status: WorkflowStatus;
  document_type_id: string;
  form_data: Record<string, unknown>;
  draft_text?: string;
  original_clauses: ClauseRecord[];
  validation_report?: Record<string, unknown>;
  placeholders_filled: Record<string, unknown>;
  placeholders_missing: string[];
  reviewer_notes?: string;
  created_at?: string;
  updated_at?: string;
  error?: string;
}

export interface DynamicSchemaResponse {
  document_type_id: string;
  display_name: string;
  fields: PlaceholderField[];
}

export interface AdminReview {
  review_id: string;
  job_id: string;
  requirement_text: string;
  edited_clause?: string | null;
  decision?: string | null;
  status: "pending" | "pending_review" | "approved" | "rejected" | string;
  submitted_by?: string | null;
  reviewed_by?: string | null;
  created_at?: string | null;
}

export interface ApprovedPolicy {
  policy_id: string;
  requirement_text: string;
  approved_clause: string;
  category?: string;
  approved_by?: string;
  approved_at?: string;
}
