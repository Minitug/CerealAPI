from unittest.mock import Mock

import pytest

from backend.Models.user import User
from backend.Repositories.user_repository import UserRepository
from backend.Services.auth_service import AuthService


@pytest.fixture
def repository():
    return Mock(spec=UserRepository)


@pytest.fixture
def service(repository):
    return AuthService(repository)


@pytest.fixture
def user(service):
    return User(
        user_id=1,
        username="testuser",
        password_hash=service.password_hash.hash("testpassword")
    )


def test_authenticate_valid_credentials(service, repository, user):
    repository.get_by_username.return_value = user

    result = service.authenticate("testuser", "testpassword")

    assert result == user
    repository.get_by_username.assert_called_once_with("testuser")


def test_authenticate_invalid_password(service, repository, user):
    repository.get_by_username.return_value = user

    result = service.authenticate("testuser", "wrongpassword")

    assert result is None


def test_authenticate_unknown_user(service, repository):
    repository.get_by_username.return_value = None

    result = service.authenticate("unknown", "testpassword")

    assert result is None


def test_create_user(service, repository):
    repository.get_by_username.return_value = None
    repository.create.side_effect = lambda user: user

    result = service.create_user("testuser", "testpassword")

    assert result.username == "testuser"
    assert result.password_hash != "testpassword"
    assert service.password_hash.verify(
        "testpassword", result.password_hash
    )

    repository.create.assert_called_once_with(result)


def test_create_user_duplicate(service, repository, user):
    repository.get_by_username.return_value = user

    with pytest.raises(ValueError, match="Username already exists"):
        service.create_user("testuser", "testpassword")

    repository.create.assert_not_called()


@pytest.mark.parametrize("username", [
    "",
    "   ",
    "a" * 101,
    "søren"
])
def test_create_user_invalid_username(service, repository, username):
    with pytest.raises(ValueError, match="Invalid username"):
        service.create_user(username, "testpassword")

    repository.get_by_username.assert_not_called()
    repository.create.assert_not_called()


@pytest.mark.parametrize("password", [
    "",
    "short",
    "1234567"
])
def test_create_user_invalid_password(service, repository, password):
    with pytest.raises(ValueError, match="Password must contain"):
        service.create_user("testuser", password)

    repository.get_by_username.assert_not_called()
    repository.create.assert_not_called()


def test_create_user_strips_username(service, repository):
    repository.get_by_username.return_value = None
    repository.create.side_effect = lambda user: user

    result = service.create_user("  testuser  ", "testpassword")

    assert result.username == "testuser"
    repository.get_by_username.assert_called_once_with("testuser")


def test_create_user_username_contains_colon(service, repository):
    with pytest.raises(ValueError, match="Username cannot contain a colon"):
        service.create_user("test:user", "testpassword")

    repository.get_by_username.assert_not_called()
    repository.create.assert_not_called()


def test_create_user_non_ascii_password(service, repository):
    with pytest.raises(ValueError, match="Password must contain only ASCII"):
        service.create_user("testuser", "testpåssword")

    repository.get_by_username.assert_not_called()
    repository.create.assert_not_called()
