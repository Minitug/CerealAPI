from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials

from backend.Dependencies.auth import (
    bearer_security, get_auth_service, get_session_service,
    require_authentication, require_session
)
from backend.Models.user import User
from backend.Schemas.auth_schema import AuthenticatedUser, LoginRequest, LoginResponse
from backend.Services.auth_service import AuthService
from backend.Services.session_service import SessionService


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.post("/login")
def login(
    request: LoginRequest,
    response: Response,
    auth: AuthService = Depends(get_auth_service),
    sessions: SessionService = Depends(get_session_service)
) -> LoginResponse:
    user = auth.authenticate(request.username, request.password.get_secret_value())
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password."
        )

    response.headers["Cache-Control"] = "no-store"
    return LoginResponse(
        access_token=sessions.create(user.user_id),
        user=AuthenticatedUser(user_id=user.user_id, username=user.username)
    )


@router.post("/logout", status_code=204, dependencies=[Depends(require_session)])
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_security),
    sessions: SessionService = Depends(get_session_service)
) -> None:
    sessions.revoke(credentials.credentials)


@router.get("/me")
def get_current_user(
    user: User = Depends(require_authentication)
) -> dict:
    return {
        "user_id": user.user_id,
        "username": user.username
    }
