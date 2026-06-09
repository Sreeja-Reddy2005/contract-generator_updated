from app.db.database import SessionLocal
from app.db.models import GeneratedContract

def get_next_version(job_id: str):

    db = SessionLocal()

    try:

        latest = (
            db.query(GeneratedContract)
            .filter(
                GeneratedContract.job_id == job_id
            )
            .order_by(
                GeneratedContract.version.desc()
            )
            .first()
        )

        if not latest:
            return 1

        return latest.version + 1

    finally:
        db.close()