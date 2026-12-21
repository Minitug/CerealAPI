from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials, HTTPBearer
)

from backend.Models.user import User
from backend.Repositories.session_repository import SessionRepository
from backend.Repositories.user_repository import UserRepository
from backend.Schemas.auth_schema import AuthenticatedUser
from backend.Services.auth_service import AuthService
from backend.Services.session_service import SessionService


security = HTTPBasic()
auth_service = AuthService(UserRepository())
bearer_security = HTTPBearer(auto_error=False)
session_service = SessionService(SessionRepository())


def get_session_service() -> SessionService:
    return session_service


def require_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_security),
    service: SessionService = Depends(get_session_service)
) -> AuthenticatedUser:
    user = service.get_user(credentials.credentials) if credentials else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    return AuthenticatedUser(user_id=user[0], username=user[1])


def get_auth_service() -> AuthService:
    return auth_service


def require_authentication(
    credentials: HTTPBasicCredentials = Depends(security),
    service: AuthService = Depends(get_auth_service)
) -> User:

    user = service.authenticate(
        credentials.username,
        credentials.password
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Basic"}
        )

    return user
