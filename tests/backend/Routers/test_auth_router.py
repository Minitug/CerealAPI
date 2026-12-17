from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.Dependencies.auth import get_auth_service
from backend.Models.user import User
from backend.Routers.auth_router import router


@pytest.fixture
def auth_service():
    return Mock()


@pytest.fixture
def client(auth_service):
    app = FastAPI()
    app.include_router(router)

    app.dependency_overrides[get_auth_service] = (
        lambda: auth_service
    )

    with TestClient(app) as client:
        yield client


def test_get_current_user(client, auth_service):
    auth_service.authenticate.return_value = User(
        user_id=1,
        username="admin",
        password_hash="test-hash"
    )

    response = client.get(
        "/api/auth/me",
        auth=("admin", "password")
    )

    assert response.status_code == 200
    assert response.json() == {
        "user_id": 1,
        "username": "admin"
    }

    auth_service.authenticate.assert_called_once_with(
        "admin", "password"
    )


def test_get_current_user_without_credentials(
    client, auth_service
):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Basic"

    auth_service.authenticate.assert_not_called()


@pytest.mark.parametrize(
    "username,password",
    [
        ("unknown", "password"),
        ("admin", "incorrect")
    ]
)
def test_get_current_user_invalid_credentials(
    client, auth_service, username, password
):
    auth_service.authenticate.return_value = None

    response = client.get(
        "/api/auth/me",
        auth=(username, password)
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Basic"
    assert response.json() == {
        "detail": "Invalid username or password."
    }

    auth_service.authenticate.assert_called_once_with(
        username, password
    )