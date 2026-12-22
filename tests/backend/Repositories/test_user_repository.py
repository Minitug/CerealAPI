from unittest.mock import MagicMock, patch

import pytest

from backend.Models.user import User
from backend.Repositories.user_repository import UserRepository


@pytest.fixture
def repository():
    return UserRepository()


@pytest.fixture
def connection():
    with patch(
        "backend.Repositories.user_repository.get_connection"
    ) as mock_get_connection:
        yield mock_get_connection.return_value


@pytest.fixture
def cursor(connection):
    return connection.cursor.return_value


def test_get_by_username(repository, cursor):
    cursor.fetchone.return_value = MagicMock(
        UserID=1,
        Username="testuser",
        PasswordHash="hashed-password"
    )

    result = repository.get_by_username("testuser")

    assert result == User(
        user_id=1,
        username="testuser",
        password_hash="hashed-password"
    )

    cursor.execute.assert_called_once()

    query, parameters = cursor.execute.call_args.args

    assert "WHERE Username = ?" in query
    assert parameters == ("testuser",)


def test_get_by_username_not_found(repository, cursor):
    cursor.fetchone.return_value = None

    result = repository.get_by_username("unknown")

    assert result is None


def test_create_user(repository, connection, cursor):
    user = User(
        username="testuser",
        password_hash="hashed-password"
    )

    cursor.fetchone.return_value = MagicMock(UserID=1)

    result = repository.create(user)

    assert result == User(
        user_id=1,
        username="testuser",
        password_hash="hashed-password"
    )

    cursor.execute.assert_called_once()

    query, parameters = cursor.execute.call_args.args

    assert "INSERT INTO dbo.Users" in query
    assert "OUTPUT INSERTED.UserID" in query
    assert parameters == ("testuser", "hashed-password")

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


def test_create_user_database_error(
    repository, connection, cursor
):
    user = User(
        username="testuser",
        password_hash="hashed-password"
    )

    cursor.execute.side_effect = RuntimeError("Database error")

    with pytest.raises(RuntimeError, match="Database error"):
        repository.create(user)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


def test_create_user_missing_id(
    repository, connection, cursor
):
    user = User(
        username="testuser",
        password_hash="hashed-password"
    )

    cursor.fetchone.return_value = None

    with pytest.raises(RuntimeError, match="Failed to create user"):
        repository.create(user)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()
