"""Review Agent - human-in-the-loop gate."""

from app.agents.state import ContractWorkflowState
from app.core.logging_config import get_logger
from app.models.schemas import WorkflowStatus
from app.services.metadata_store import get_metadata_store

logger = get_logger(__name__)


def review_node(state: ContractWorkflowState) -> ContractWorkflowState:
    """Prepare document for human review - pause workflow."""
    job_id = state.get("job_id", "")

    logger.info("review_agent_start", job_id=job_id)

    store = get_metadata_store()
    store.update_job(job_id, status=WorkflowStatus.PENDING_REVIEW)

    return {
        **state,
        "status": WorkflowStatus.PENDING_REVIEW,
        "requires_human_review": True,
        "error": None,
    }


def human_review_gate(state: ContractWorkflowState) -> str:
    """Route based on human approval status."""
    if state.get("reviewer_approved") is True:
        return "approved"
    if state.get("reviewer_approved") is False:
        return "rejected"
    return "pending"


def apply_human_decision(
    job_id: str,
    approved: bool,
    edited_text: str | None = None,
    notes: str | None = None,
) -> ContractWorkflowState:
    store = get_metadata_store()
    job = store.get_job(job_id)
    if not job:
        raise ValueError(f"Job not found: {job_id}")

    status = WorkflowStatus.APPROVED if approved else WorkflowStatus.REJECTED
    updates: dict = {
        "status": status,
        "reviewer_notes": notes,
    }
    if edited_text:
        updates["draft_text"] = edited_text

    store.update_job(job_id, **updates)

    return {
        "job_id": job_id,
        "document_type_id": job.document_type_id,
        "form_data": job.form_data,
        "draft_text": edited_text or job.draft_text,
        "retrieved_clauses": job.original_clauses,
        "original_clause_text": "\n\n".join(c.content for c in job.original_clauses),
        "status": status,
        "reviewer_approved": approved,
        "edited_text": edited_text,
        "reviewer_notes": notes,
        "validation_report": job.validation_report,
        "assembly_report": (job.validation_report or {}).get("assembly_report", {}),
        "requires_human_review": False,
    }

def apply_requirement_review(
    job_id: str,
    decision: str,
    requirement_text: str,
    edited_clause: str | None = None,
):
    print("===== APPLY REQUIREMENT REVIEW =====")
    print("JOB ID:", job_id)
    print("DECISION:", decision)
    print("REQUIREMENT:", requirement_text)
    print("EDITED CLAUSE:", edited_clause)

    store = get_metadata_store()

    job = store.get_job(job_id)
    print("JOB FOUND:", job is not None)

    if not job:
        raise ValueError("Job not found")

    draft = job.draft_text or ""
    print("OLD DRAFT LENGTH:", len(draft))

    clause_text = edited_clause or requirement_text

    if decision == "approve":

        if clause_text not in draft:
            draft += (
                "\n\nADDITIONAL APPROVED REQUIREMENTS\n\n"
                + clause_text
            )

    elif decision == "reject":

        if clause_text not in draft:
            draft += (
                "\n\nADMIN REJECTED REQUIREMENTS\n\n"
                + clause_text
            )

    elif decision == "convert_to_policy":

        from uuid import uuid4
        from app.db.database import SessionLocal
        from app.db.models import ApprovedPolicy

        db = SessionLocal()

        try:
            policy = ApprovedPolicy(
                policy_id=str(uuid4()),
                requirement_text=requirement_text,
                approved_clause=clause_text,
                category="human_review",
                approved_by="admin"
            )

            db.add(policy)
            db.commit()

        finally:
            db.close()

        if clause_text not in draft:
            draft += (
                "\n\nADDITIONAL APPROVED REQUIREMENTS\n\n"
                + clause_text
            )

    print("NEW DRAFT LENGTH:", len(draft))

    store.update_job(
        job_id,
        draft_text=draft,
    )

    updated_job = store.get_job(job_id)

    print("JOB UPDATED")
    print(
        "UPDATED LENGTH:",
        len(updated_job.draft_text or "")
    )

    return draft