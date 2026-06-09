from app.db.database import SessionLocal
from app.db.models import User


class AuthService:

    def login(
        self,
        username: str,
        password: str,
    ):
        db = SessionLocal()

        try:

            user = (
                db.query(User)
                .filter(
                    User.username == username
                )
                .first()
            )

            if not user:
                return None

            if user.password != password:
                return None

            return user

        finally:
            db.close()


_auth_service = AuthService()


def get_auth_service():
    return _auth_service