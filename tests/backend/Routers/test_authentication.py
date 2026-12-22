from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.Dependencies.auth import get_session_service
from backend.Routers.cereal_router import get_cereal_service
from backend.Services.session_service import SessionService
from backend.Services.cereal_service import CerealService
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse


@pytest.fixture
def session_service():
    return Mock(spec=SessionService)


@pytest.fixture
def cereal_service():
    return Mock(spec=CerealService)


@pytest.fixture
def client(session_service, cereal_service):
    app.dependency_overrides[get_session_service] = lambda: session_service
    app.dependency_overrides[get_cereal_service] = lambda: cereal_service

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_session_service, None)
        app.dependency_overrides.pop(get_cereal_service, None)


@pytest.fixture
def request_body(cereal_data):
    return CerealRequest(**cereal_data).model_dump(mode="json")


@pytest.fixture
def cereal_response(cereal_data):
    return CerealResponse(
        **cereal_data,
        cereal_id=1,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )


PROTECTED_ENDPOINTS = [
    ("POST", "/api/cereals", "create", 201),
    ("PUT", "/api/cereals/1", "update", 200),
    ("DELETE", "/api/cereals/1", "delete", 204)
]


def test_get_without_authentication(
    client, session_service, cereal_service
):
    cereal_service.get_all.return_value = []

    response = client.get("/api/cereals")

    assert response.status_code == 200
    session_service.get_user.assert_not_called()


@pytest.mark.parametrize(
    "method,path,operation,expected_status",
    PROTECTED_ENDPOINTS
)
def test_missing_credentials(
    client, session_service, cereal_service, request_body,
    method, path, operation, expected_status
):
    response = client.request(
        method,
        path,
        json=request_body
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

    session_service.get_user.assert_not_called()
    getattr(cereal_service, operation).assert_not_called()


@pytest.mark.parametrize(
    "method,path,operation,expected_status",
    PROTECTED_ENDPOINTS
)
def test_invalid_credentials(
    client, session_service, cereal_service, request_body,
    method, path, operation, expected_status
):
    session_service.get_user.return_value = None

    response = client.request(
        method,
        path,
        json=request_body,
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired session."
    assert response.headers["WWW-Authenticate"] == "Bearer"

    session_service.get_user.assert_called_once_with(
        "invalid-token"
    )

    getattr(cereal_service, operation).assert_not_called()


@pytest.mark.parametrize(
    "method,path,operation,expected_status",
    PROTECTED_ENDPOINTS
)
def test_valid_credentials(
    client, session_service, cereal_service, request_body,
    cereal_response, method, path, operation, expected_status
):
    session_service.get_user.return_value = (1, "testuser")

    cereal_service.create.return_value = cereal_response
    cereal_service.update.return_value = cereal_response
    cereal_service.delete.return_value = None

    response = client.request(
        method,
        path,
        json=request_body,
        headers={"Authorization": "Bearer valid-token"}
    )

    assert response.status_code == expected_status

    session_service.get_user.assert_called_once_with(
        "valid-token"
    )

    getattr(cereal_service, operation).assert_called_once()


def test_get_image_without_authentication(
    client, session_service, cereal_service, tmp_path
):
    image = tmp_path / "Cheerios.jpg"
    image.write_bytes(b"test-image-content")

    cereal_service.get_image.return_value = image

    response = client.get("/api/cereals/1/image")

    assert response.status_code == 200
    assert response.content == b"test-image-content"

    session_service.get_user.assert_not_called()
    cereal_service.get_image.assert_called_once_with(1)
