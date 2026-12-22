from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.user import User


class UserRepository:

    def get_by_username(self, username: str) -> User | None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT UserID, Username, PasswordHash
                FROM dbo.Users
                WHERE Username = ?
            """, (username,))

            row = cursor.fetchone()

            if row is None:
                return None

            return User(
                user_id=row.UserID,
                username=row.Username,
                password_hash=row.PasswordHash
            )

    def create(self, user: User) -> User:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            try:
                cursor.execute("""
                    INSERT INTO dbo.Users (Username, PasswordHash)
                    OUTPUT INSERTED.UserID
                    VALUES (?, ?)
                """, (user.username, user.password_hash))

                row = cursor.fetchone()

                if row is None:
                    raise RuntimeError("Failed to create user.")

                created_user = User(
                    user_id=row.UserID,
                    username=user.username,
                    password_hash=user.password_hash
                )

                conn.commit()

                return created_user

            except Exception:
                conn.rollback()
                raise
