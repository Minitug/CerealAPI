from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from backend.Models.user import User
from backend.Repositories.user_repository import UserRepository
from backend.Services.auth_service import AuthService


security = HTTPBasic()
auth_service = AuthService(UserRepository())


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