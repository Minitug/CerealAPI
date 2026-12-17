from fastapi import APIRouter, Depends

from backend.Dependencies.auth import require_authentication
from backend.Models.user import User


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.get("/me")
def get_current_user(
    user: User = Depends(require_authentication)
) -> dict:
    return {
        "user_id": user.user_id,
        "username": user.username
    }