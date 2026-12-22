from hashlib import sha256
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.Dependencies.auth import get_auth_service, get_session_service
from backend.Models.user import User
from backend.Repositories.session_repository import SessionRepository
from backend.Services.auth_service import AuthService
from backend.Services.session_service import SessionService
from backend.main import app


@pytest.fixture
def session_api(monkeypatch):
    auth = Mock(spec=AuthService)
    repository = Mock(spec=SessionRepository)
    sessions = SessionService(repository, lifetime_seconds=60)
    monkeypatch.setitem(app.dependency_overrides, get_auth_service, lambda: auth)
    monkeypatch.setitem(app.dependency_overrides, get_session_service, lambda: sessions)
    with TestClient(app) as client:
        yield client, auth, repository


def test_login_stores_only_token_digest(session_api):
    client, auth, repository = session_api
    auth.authenticate.return_value = User(
        user_id=1, username="admin", password_hash="stored hash"
    )

    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "password"}
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["user"] == {"user_id": 1, "username": "admin"}
    token = response.json()["access_token"]
    repository.create.assert_called_once_with(sha256(token.encode()).digest(), 1, 60)
    auth.authenticate.assert_called_once_with("admin", "password")


def test_invalid_login_creates_no_session(session_api):
    client, auth, repository = session_api
    auth.authenticate.return_value = None

    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "wrong"}
    )

    assert response.status_code == 401
    repository.create.assert_not_called()


def test_logout_revokes_the_presented_session(session_api):
    client, _, repository = session_api
    repository.get_user.side_effect = [(1, "admin"), None]
    headers = {"Authorization": "Bearer session-token"}
    digest = sha256(b"session-token").digest()

    response = client.post("/api/auth/logout", headers=headers)

    assert response.status_code == 204
    repository.get_user.assert_called_once_with(digest)
    repository.delete.assert_called_once_with(digest)
    assert client.post("/api/auth/logout", headers=headers).status_code == 401
    repository.delete.assert_called_once_with(digest)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer expired-token"}])
def test_logout_rejects_missing_or_inactive_session(session_api, headers):
    client, _, repository = session_api
    repository.get_user.return_value = None

    response = client.post("/api/auth/logout", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    repository.delete.assert_not_called()
