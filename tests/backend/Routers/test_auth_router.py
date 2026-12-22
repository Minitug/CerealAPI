from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.Dependencies.auth import get_session_service
from backend.Routers.auth_router import router


@pytest.fixture
def session_service():
    return Mock()


@pytest.fixture
def client(session_service):
    app = FastAPI()
    app.include_router(router)

    app.dependency_overrides[get_session_service] = (
        lambda: session_service
    )

    with TestClient(app) as client:
        yield client


def test_get_current_user(client, session_service):
    session_service.get_user.return_value = (1, "admin")

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer valid-token"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "user_id": 1,
        "username": "admin"
    }

    session_service.get_user.assert_called_once_with(
        "valid-token"
    )


def test_get_current_user_without_credentials(
    client, session_service
):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

    session_service.get_user.assert_not_called()


def test_get_current_user_invalid_credentials(client, session_service):
    session_service.get_user.return_value = None

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {
        "detail": "Invalid or expired session."
    }

    session_service.get_user.assert_called_once_with(
        "invalid-token"
    )
