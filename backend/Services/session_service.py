from hashlib import sha256
from secrets import token_urlsafe

from backend.Repositories.session_repository import SessionRepository


class SessionService:

    def __init__(self, repository: SessionRepository, lifetime_seconds: int = 3600):
        self.repository = repository
        self.lifetime_seconds = lifetime_seconds

    def create(self, user_id: int) -> str:
        token = token_urlsafe(32)
        self.repository.create(self.token_digest(token), user_id, self.lifetime_seconds)
        return token

    def get_user(self, token: str) -> tuple[int, str] | None:
        return self.repository.get_user(self.token_digest(token))

    def revoke(self, token: str) -> None:
        self.repository.delete(self.token_digest(token))

    @staticmethod
    def token_digest(token: str) -> bytes:
        return sha256(token.encode("utf-8")).digest()
