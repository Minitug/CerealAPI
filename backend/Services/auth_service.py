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

    def validate_username(self, username: str) -> str:
        username = username.strip()

        if not username or len(username) > 100 or not username.isascii():
            raise ValueError("Invalid username.")

        if ":" in username:
            raise ValueError("Username cannot contain a colon.")

        if self.repository.get_by_username(username) is not None:
            raise ValueError("Username already exists.")

        return username

    def validate_password(self, password: str) -> None:
        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if not password.isascii():
            raise ValueError("Password must contain only ASCII characters.")

    def create_user(self, username: str, password: str) -> User:
        self.validate_password(password)
        username = self.validate_username(username)

        user = User(
            username=username,
            password_hash=self.password_hash.hash(password)
        )

        return self.repository.create(user)
