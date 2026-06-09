from fastapi import APIRouter, HTTPException

from app.db.database import SessionLocal
from app.db.models import HumanReviewQueue
from fastapi import Body

from app.agents.nodes.review import apply_requirement_review

router = APIRouter(
prefix="/api/v1/admin",
tags=["admin"],
)

from uuid import uuid4
from datetime import datetime

from app.db.models import (
    HumanReviewQueue,
    ApprovedPolicy,
    Job,
)

@router.get("/reviews")
def get_reviews():

    db = SessionLocal()

    try:

        reviews = (
            db.query(HumanReviewQueue)
            .all()
        )

        return reviews

    finally:
        db.close()


@router.post("/reviews/{review_id}/approve")
def approve_review(
review_id: str,
payload: dict = Body(...)
):
    
    db = SessionLocal()
    try:
        review = (
            db.query(HumanReviewQueue)
            .filter(
                HumanReviewQueue.review_id == review_id
            )
            .first()
        )
        if not review:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )
        review.status = "approved"
        review.decision = "approve"
        review.edited_clause = payload.get(
            "edited_clause"
        )
        apply_requirement_review(

            job_id=review.job_id,
            decision="approve",
            requirement_text=review.requirement_text,
            edited_clause=review.edited_clause
            or review.requirement_text
        )
        review.notification_sent = False
        job = (
            db.query(Job)
            .filter(Job.job_id == review.job_id)
            .first()
            )

        if job:
            job.status = "approved"
        db.commit()

        return {
            "message": "Review approved"
        }

    finally:
        db.close()


@router.post("/reviews/{review_id}/reject")
def reject_review(review_id: str):

    db = SessionLocal()

    try:

        review = (
            db.query(HumanReviewQueue)
            .filter(
                HumanReviewQueue.review_id == review_id
            )
            .first()
        )

        if not review:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )

        review.status = "rejected"
        review.decision = "reject"
        review.notification_sent = False
        job = (

            db.query(Job)
            .filter(Job.job_id == review.job_id)
            .first()
            )

        if job:
            job.status = "rejected"

        db.commit()

        return {
            "message": "Review rejected"
        }

    finally:
        db.close()


@router.post("/reviews/{review_id}/convert-policy")
def convert_to_policy(
    review_id: str,
):

    db = SessionLocal()

    try:

        review = (
            db.query(HumanReviewQueue)
            .filter(
                HumanReviewQueue.review_id == review_id
            )
            .first()
        )

        if not review:
            raise HTTPException(
                status_code=404,
                detail="Review not found",
            )

        policy = ApprovedPolicy(
            policy_id=str(uuid4()),
            requirement_text=review.requirement_text,
            approved_clause=review.edited_clause
            or review.requirement_text,
            category="human_review",
            approved_by="admin",
            approved_at=datetime.utcnow(),
        )
        review.notification_sent = False
        db.add(policy)

        review.status = "approved"
        review.decision = "convert_to_policy"
        job = (
            db.query(Job)
            .filter(Job.job_id == review.job_id)
            .first()
        )

        if job:
            job.status = "approved"

        apply_requirement_review(
            job_id=review.job_id,
            decision="convert_to_policy",
            requirement_text=review.requirement_text,
            edited_clause=review.edited_clause
            or review.requirement_text
        )

        db.commit()

        return {
            "message": "Policy added successfully"
        }

    finally:
        db.close()