from pwdlib import PasswordHash

from backend.Models.user import User
from backend.Repositories.user_repository import UserRepository


class AuthService:

    def __init__(self, repository: UserRepository):
        self.repository = repository
        self.password_hash = PasswordHash.recommended()
        self.dummy_hash = self.password_hash.hash("dummy-password")

    def authenticate(self, username: str, password: str) -> User | None:
        user = self.repository.get_by_username(username)

        if user is None:
            self.password_hash.verify(password, self.dummy_hash)
            return None

        if not self.password_hash.verify(password, user.password_hash):
            return None

        return user

    def create_user(self, username: str, password: str) -> User:
        username = username.strip()

        if not username or len(username) > 100:
            raise ValueError("Invalid username.")

        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters.")

        if self.repository.get_by_username(username) is not None:
            raise ValueError("Username already exists.")

        user = User(
            username=username,
            password_hash=self.password_hash.hash(password)
        )

        return self.repository.create(user)