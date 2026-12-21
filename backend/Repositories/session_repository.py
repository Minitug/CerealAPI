from contextlib import closing

from backend.Database.connection import get_connection


class SessionRepository:

    def create(self, digest: bytes, user_id: int, lifetime_seconds: int) -> None:
        with closing(get_connection()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM dbo.AuthSessions WHERE ExpiresAt <= SYSUTCDATETIME()
            """)
            cursor.execute("""
                INSERT INTO dbo.AuthSessions (TokenDigest, UserID, ExpiresAt)
                VALUES (?, ?, DATEADD(second, ?, SYSUTCDATETIME()))
            """, (digest, user_id, lifetime_seconds))

    def get_user(self, digest: bytes) -> tuple[int, str] | None:
        with closing(get_connection()) as conn:
            row = conn.cursor().execute("""
                SELECT u.UserID, u.Username
                FROM dbo.AuthSessions AS s
                JOIN dbo.Users AS u ON u.UserID = s.UserID
                WHERE s.TokenDigest = ? AND s.ExpiresAt > SYSUTCDATETIME()
            """, (digest,)).fetchone()

            if row is None:
                return None
            return row.UserID, row.Username

    def delete(self, digest: bytes) -> None:
        with closing(get_connection()) as conn, conn:
            conn.cursor().execute("""
                DELETE FROM dbo.AuthSessions WHERE TokenDigest = ?
            """, (digest,))
