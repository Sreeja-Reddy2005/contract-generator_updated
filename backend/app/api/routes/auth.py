from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    LoginRequest,
    LoginResponse,
)

from app.services.auth_service import (
    get_auth_service,
)

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["auth"],
)


@router.post(
    "/login",
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
):
    auth_service = get_auth_service()

    user = auth_service.login(
        request.username,
        request.password,
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    return LoginResponse(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
    )