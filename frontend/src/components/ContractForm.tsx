"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { FileText, Send } from "lucide-react";
import { api } from "@/lib/api";
import type { DocumentTypeMetadata, PlaceholderField } from "@/types";
import { Card, ErrorState, Skeleton, SuccessNotice } from "@/components/ui";
import { Field, SelectInput, TextArea, TextInput } from "@/components/FormControls";

type Values = Record<string, string>;

function labelFor(field: PlaceholderField) {
  return field.label || field.name.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function inputType(field: PlaceholderField) {
  const type = field.field_type?.toLowerCase();
  if (type?.includes("date")) return "date";
  if (type?.includes("number") || type?.includes("amount")) return "number";
  return "text";
}

export function ContractForm() {
  const router = useRouter();
  const [documentTypes, setDocumentTypes] = useState<DocumentTypeMetadata[]>([]);
  const [documentTypeId, setDocumentTypeId] = useState("");
  const [fields, setFields] = useState<PlaceholderField[]>([]);
  const [values, setValues] = useState<Values>({});
  const [requirements, setRequirements] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const saved = localStorage.getItem("draft_contract_form");
    if (!saved) return;
    try {
      const parsed = JSON.parse(saved) as {
        documentTypeId?: string;
        values?: Values;
        requirements?: string;
      };
      setDocumentTypeId(parsed.documentTypeId || "");
      setValues(parsed.values || {});
      setRequirements(parsed.requirements || "");
    } catch {
      localStorage.removeItem("draft_contract_form");
    }
  }, []);

  useEffect(() => {
    api
      .listDocumentTypes()
      .then((res) => setDocumentTypes(res.document_types))
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!documentTypeId) {
      setFields([]);
      return;
    }
    setError("");
    setLoading(true);
    api
      .getSchema(documentTypeId)
      .then((schema) => {
        setFields(schema.fields);
        setValues((prev) => {
          const next = { ...prev };
          schema.fields.forEach((field) => {
            if (!next[field.name] && field.default_value) next[field.name] = field.default_value;
          });
          return next;
        });
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [documentTypeId]);

  const missingRequired = useMemo(
    () => fields.filter((field) => field.required && !String(values[field.name] || "").trim()),
    [fields, values],
  );

  async function submit() {
    if (!documentTypeId) {
      setError("Select a document type.");
      return;
    }
    if (missingRequired.length) {
      setError(`Fill required fields: ${missingRequired.map(labelFor).join(", ")}`);
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");
    localStorage.setItem(
      "draft_contract_form",
      JSON.stringify({ documentTypeId, values, requirements }),
    );

    try {
      const response = await api.generate({
        document_type_id: documentTypeId,
        form_data: requirements.trim() ? { ...values, requirements_text: requirements.trim() } : values,
        requirements_text: requirements.trim() || undefined,
      });
      localStorage.setItem("last_job_id", response.job_id);
      setSuccess("Contract request created. Opening request details.");
      router.push(`/user/requests/${response.job_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Contract generation failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
      <Card>
        <div className="mb-5 flex items-center gap-3">
          <div className="rounded-md bg-blue-50 p-2 text-brand">
            <FileText size={20} />
          </div>
          <div>
            <h2 className="text-lg font-semibold">Generate Contract</h2>
            <p className="text-sm text-muted">Select a template, complete its fields, and add custom requirements.</p>
          </div>
        </div>

        <div className="space-y-5">
          {error && <ErrorState message={error} />}
          {success && <SuccessNotice message={success} />}

          <Field label="Document Type" required>
            <SelectInput value={documentTypeId} onChange={(event) => setDocumentTypeId(event.target.value)}>
              <option value="">Select document type</option>
              {documentTypes.map((doc) => (
                <option key={doc.document_type_id} value={doc.document_type_id}>
                  {doc.display_name}
                </option>
              ))}
            </SelectInput>
          </Field>

          {loading ? (
            <Skeleton rows={4} />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {fields.map((field) => (
                <Field
                  key={field.name}
                  label={labelFor(field)}
                  required={field.required}
                  hint={field.description}
                >
                  <TextInput
                    type={inputType(field)}
                    value={values[field.name] || ""}
                    required={field.required}
                    placeholder={field.default_value || field.name}
                    onChange={(event) =>
                      setValues((prev) => ({ ...prev, [field.name]: event.target.value }))
                    }
                  />
                </Field>
              ))}
            </div>
          )}

          <Field label="Additional Requirements">
            <TextArea
              rows={6}
              value={requirements}
              placeholder="Example: Include a custom payment milestone, escalation clause, or admin-reviewed commercial requirement."
              onChange={(event) => setRequirements(event.target.value)}
            />
          </Field>

          <div className="flex justify-end">
            <button
              onClick={submit}
              disabled={submitting || loading}
              className="inline-flex items-center gap-2 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Send size={16} />
              {submitting ? "Submitting..." : "Submit Contract"}
            </button>
          </div>
        </div>
      </Card>

      <Card className="h-fit">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-muted">Request Flow</h3>
        <div className="mt-4 space-y-4 text-sm">
          {["Generate Contract", "Human Review Created", "Admin Approves Or Rejects", "Final Contract Updates"].map(
            (step, index) => (
              <div key={step} className="flex gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold text-slate-700">
                  {index + 1}
                </span>
                <span className="pt-1 text-slate-700">{step}</span>
              </div>
            ),
          )}
        </div>
      </Card>
    </div>
  );
}
