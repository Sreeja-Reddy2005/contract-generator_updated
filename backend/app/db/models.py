from sqlalchemy import Column, String, Text, DateTime, Integer, JSON
from sqlalchemy.orm import declarative_base
from datetime import datetime
from datetime import datetime
from sqlalchemy import Column, String, DateTime
from sqlalchemy import Boolean

Base = declarative_base()


class DocumentType(Base):
    __tablename__ = "document_types"

    document_type_id = Column(String, primary_key=True)
    display_name = Column(String)
    description = Column(Text)
    category = Column(String)

    placeholders = Column(JSON)
    clause_count = Column(Integer, default=0)

    metadata_json = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"

    job_id = Column(String, primary_key=True)

    document_type_id = Column(String)
    status = Column(String)

    form_data = Column(JSON)

    draft_text = Column(Text)

    validation_report = Column(JSON)

    placeholders_filled = Column(JSON)
    placeholders_missing = Column(JSON)

    reviewer_notes = Column(Text)

    routing = Column(JSON)
    mandatory_dependencies = Column(JSON)
    workspace = Column(JSON)

    error = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Clause(Base):
    __tablename__ = "clauses"

    clause_id = Column(String, primary_key=True)
    document_type_id = Column(String)
    section_title = Column(String)
    content = Column(Text)
    placeholders = Column(JSON)
    order_index = Column(Integer)
    metadata_json = Column(JSON)


class GeneratedContract(Base):
    __tablename__ = "generated_contracts"

    id = Column(String, primary_key=True)

    job_id = Column(String)

    version = Column(Integer, default=1)

    document_type_id = Column(String)

    draft_text = Column(Text)

    approved_text = Column(Text)

    export_file = Column(String)

    status = Column(String)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )



class ApprovedPolicy(Base):
    __tablename__ = "approved_policies"

    policy_id = Column(String, primary_key=True)

    requirement_text = Column(Text)

    approved_clause = Column(Text)

    category = Column(String)

    approved_by = Column(String)

    approved_at = Column(DateTime)


class HumanReviewQueue(Base):
    __tablename__ = "human_review_queue"

    review_id = Column(String, primary_key=True)

    job_id = Column(String)

    requirement_text = Column(Text)

    edited_clause = Column(Text)

    decision = Column(String)

    status = Column(String)

    submitted_by = Column(String)

    reviewed_by = Column(String)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    reviewed_at = Column(DateTime)
    notification_sent = Column(Boolean, default=False)

class User(Base):
    __tablename__ = "users"

    user_id = Column(String, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)
    role = Column(String)  # admin/user
    created_at = Column(DateTime)