"""JSON metadata persistence for document types and jobs."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import Settings, get_settings
from app.core.logging_config import get_logger
from app.models.schemas import DocumentTypeMetadata, JobStatusResponse, PlaceholderField, WorkflowStatus


from app.db.database import SessionLocal
from app.db.models import DocumentType

from app.db.models import Job


logger = get_logger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MetadataStore:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.settings.ensure_directories()

    def _doc_type_path(self, document_type_id: str) -> Path:
        return self.settings.metadata_dir / "document_types" / f"{document_type_id}.json"

    def _job_path(self, job_id: str) -> Path:
        return self.settings.metadata_dir / "jobs" / f"{job_id}.json"

    def save_document_type(self, metadata: DocumentTypeMetadata) -> DocumentTypeMetadata:

        db = SessionLocal()

        try:
            now = _utcnow()

            existing = (
                db.query(DocumentType)
                .filter(DocumentType.document_type_id == metadata.document_type_id)
                .first()
            )

            if existing:
                existing.display_name = metadata.display_name
                existing.description = metadata.description
                existing.category = metadata.category
                existing.placeholders = [
                    p.model_dump() for p in metadata.placeholders
                ]
                existing.clause_count = metadata.clause_count
                existing.metadata_json = metadata.metadata
                existing.updated_at = now

            else:
                record = DocumentType(
                    document_type_id=metadata.document_type_id,
                    display_name=metadata.display_name,
                    description=metadata.description,
                    category=metadata.category,
                    placeholders=[
                        p.model_dump() for p in metadata.placeholders
                    ],
                    clause_count=metadata.clause_count,
                    metadata_json=metadata.metadata,
                    created_at=now,
                    updated_at=now,
                )
                db.add(record)

            db.commit()

            logger.info(
                "document_type_saved",
                document_type_id=metadata.document_type_id,
            )

            return metadata

        finally:
            db.close()

    def get_document_type(
    self,
    document_type_id: str,
) -> DocumentTypeMetadata | None:
        db = SessionLocal()

        try:
            record = (
                db.query(DocumentType)
                .filter(
                    DocumentType.document_type_id
                    == document_type_id
                )
                .first()
            )

            if not record:
                return None

            return DocumentTypeMetadata(
                document_type_id=record.document_type_id,
                display_name=record.display_name,
                description=record.description,
                category=record.category,
                clause_count=record.clause_count,
                placeholders=[
                    PlaceholderField.model_validate(p)
                    for p in (record.placeholders or [])
                ],
                metadata=record.metadata_json or {},
                created_at=record.created_at,
                updated_at=record.updated_at,
            )

        finally:
            db.close()



    def list_document_types(self) -> list[DocumentTypeMetadata]:
        db = SessionLocal()

        try:
            records = db.query(DocumentType).all()

            result = []

            for record in records:
                result.append(
                    DocumentTypeMetadata(
                        document_type_id=record.document_type_id,
                        display_name=record.display_name,
                        description=record.description,
                        category=record.category,
                        clause_count=record.clause_count,
                        placeholders=[
                            PlaceholderField.model_validate(p)
                            for p in (record.placeholders or [])
                        ],
                        metadata=record.metadata_json or {},
                        created_at=record.created_at,
                        updated_at=record.updated_at,
                    )
                )

            return sorted(
                result,
                key=lambda d: d.display_name
            )

        finally:
            db.close()

    def delete_document_type(self, document_type_id: str) -> bool:
        path = self._doc_type_path(document_type_id)
        if path.exists():
            path.unlink()
            return True
        return False

    def create_job(
    self,
    document_type_id: str,
    form_data: dict[str, Any],
    metadata: dict[str, Any] | None = None,
) -> str:
        db = SessionLocal()

        try:
            job_id = str(uuid4())

            record = Job(
                job_id=job_id,
                document_type_id=document_type_id,
                status=WorkflowStatus.INITIALIZED.value,
                form_data=form_data,
                validation_report={
                    "request_metadata": metadata
                } if metadata else {},
                created_at=_utcnow(),
                updated_at=_utcnow(),
            )

            db.add(record)
            db.commit()

            return job_id

        finally:
            db.close()

    def get_job(self, job_id: str) -> JobStatusResponse | None:
        db = SessionLocal()

        try:
            record = (
                db.query(Job)
                .filter(Job.job_id == job_id)
                .first()
            )

            if not record:
                return None

            return JobStatusResponse(
                job_id=record.job_id,
                status=record.status,
                document_type_id=record.document_type_id,
                form_data=record.form_data or {},
                draft_text=record.draft_text,
                validation_report=record.validation_report,
                placeholders_filled=record.placeholders_filled or {},
                placeholders_missing=record.placeholders_missing or [],
                reviewer_notes=record.reviewer_notes,
                routing=record.routing,
                mandatory_dependencies=record.mandatory_dependencies,
                workspace=record.workspace,
                created_at=record.created_at,
                updated_at=record.updated_at,
                error=record.error,
            )

        finally:
            db.close()

    def update_job(self, job_id: str, **updates: Any) -> JobStatusResponse:

        db = SessionLocal()

        try:
            record = (
                db.query(Job)
                .filter(Job.job_id == job_id)
                .first()
            )

            if not record:
                raise ValueError(f"Job not found: {job_id}")

            for key, value in updates.items():
                if hasattr(record, key):
                    setattr(record, key, value)

            record.updated_at = _utcnow()

            db.commit()
            db.refresh(record)

            return self.get_job(job_id)

        finally:
            db.close()



    def merge_placeholders(
        self,
        document_type_id: str,
        new_placeholders: list[str],
        display_name: str | None = None,
    ) -> DocumentTypeMetadata:
        existing = self.get_document_type(document_type_id)
        from app.services.placeholder_engine import build_schema_from_placeholders

        if existing:
            all_names = sorted(set(p.name for p in existing.placeholders) | set(new_placeholders))
            fields = build_schema_from_placeholders(all_names, existing.metadata)
            existing.placeholders = fields
            existing.clause_count = existing.clause_count
            if display_name:
                existing.display_name = display_name
            return self.save_document_type(existing)

        fields = build_schema_from_placeholders(new_placeholders)
        meta = DocumentTypeMetadata(
            document_type_id=document_type_id,
            display_name=display_name or document_type_id,
            placeholders=fields,
            clause_count=0,
        )
        return self.save_document_type(meta)


_metadata_store: MetadataStore | None = None


def get_metadata_store() -> MetadataStore:
    global _metadata_store
    if _metadata_store is None:
        _metadata_store = MetadataStore()
    return _metadata_store
