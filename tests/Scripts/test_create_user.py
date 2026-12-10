from unittest.mock import Mock, patch

import pytest

from backend.Models.user import User
from backend.Scripts.create_user import main


@pytest.fixture
def service():
    with patch(
        "backend.Scripts.create_user.AuthService"
    ) as mock_service:
        yield mock_service.return_value


@pytest.fixture
def password_prompt():
    with patch(
        "backend.Scripts.create_user.getpass"
    ) as mock_getpass:
        yield mock_getpass


@pytest.fixture
def arguments(monkeypatch):
    monkeypatch.setattr(
        "sys.argv", ["create_user.py", "testuser"]
    )


def test_create_user_success(
    service, password_prompt, arguments, capsys
):
    password_prompt.side_effect = [
        "testpassword", "testpassword"
    ]

    service.create_user.return_value = User(
        user_id=1,
        username="testuser",
        password_hash="hashed-password"
    )

    main()

    service.create_user.assert_called_once_with(
        "testuser", "testpassword"
    )

    output = capsys.readouterr()

    assert "User 'testuser' created successfully." in output.out
    assert "User ID: 1" in output.out
    assert "testpassword" not in output.out


def test_password_mismatch(
    service, password_prompt, arguments, capsys
):
    password_prompt.side_effect = [
        "testpassword", "differentpassword"
    ]

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 1
    assert "Passwords do not match." in capsys.readouterr().err

    service.create_user.assert_not_called()


@pytest.mark.parametrize("message", [
    "Invalid username.",
    "Password must contain at least 8 characters.",
    "Username already exists."
])
def test_create_user_validation_error(
    service, password_prompt, arguments, capsys, message
):
    password_prompt.side_effect = [
        "testpassword", "testpassword"
    ]

    service.create_user.side_effect = ValueError(message)

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 1
    assert message in capsys.readouterr().err


def test_missing_username(
    service, password_prompt, monkeypatch, capsys
):
    monkeypatch.setattr("sys.argv", ["create_user.py"])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert "username" in capsys.readouterr().err

    password_prompt.assert_not_called()
    service.create_user.assert_not_called()