import pytest
from unittest.mock import Mock
from fastapi.testclient import TestClient


from backend.main import app
from backend.Routers.cereal_router import get_cereal_service
from backend.Services.cereal_service import CerealService
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse
from backend.Dependencies.auth import require_authentication
from backend.Models.user import User
from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError,
    InvalidFilterError,
    CerealImageNotFoundError
)


@pytest.fixture
def service():
    return Mock(spec=CerealService)


@pytest.fixture
def client(service):
    app.dependency_overrides[get_cereal_service] = lambda: service

    app.dependency_overrides[require_authentication] = lambda: User(
        user_id=1,
        username="testuser",
        password_hash="dummy-hash"
    )

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_cereal_service, None)
        app.dependency_overrides.pop(require_authentication, None)


@pytest.fixture
def cereal_response(cereal_data):
    return CerealResponse(
        **cereal_data,
        cereal_id=1,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )


@pytest.fixture
def request_body(cereal_data):
    return CerealRequest(**cereal_data).model_dump(mode="json")


def test_get_all(client, service, cereal_response):
    service.get_all.return_value = [cereal_response]

    response = client.get("/api/cereals")

    assert response.status_code == 200
    assert response.json() == [
        cereal_response.model_dump(mode="json")
    ]

    service.get_all.assert_called_once_with({})


def test_get_all_empty(client, service):
    service.get_all.return_value = []

    response = client.get("/api/cereals")

    assert response.status_code == 200
    assert response.json() == []


def test_get_by_id(client, service, cereal_response):
    service.get_by_id.return_value = cereal_response

    response = client.get("/api/cereals/1")

    assert response.status_code == 200
    assert response.json() == cereal_response.model_dump(mode="json")

    service.get_by_id.assert_called_once_with(1)


def test_get_by_id_not_found(client, service):
    service.get_by_id.side_effect = CerealNotFoundError(
        "Cereal 999 does not exist."
    )

    response = client.get("/api/cereals/999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Cereal 999 does not exist."
    }


def test_get_by_id_invalid(client, service):
    response = client.get("/api/cereals/abc")

    assert response.status_code == 422

    service.get_by_id.assert_not_called()


def test_create(client, service, request_body, cereal_response):
    service.create.return_value = cereal_response

    response = client.post("/api/cereals", json=request_body)

    assert response.status_code == 201
    assert response.json() == cereal_response.model_dump(mode="json")

    service.create.assert_called_once_with(
        CerealRequest(**request_body)
    )


def test_create_duplicate(client, service, request_body):
    service.create.side_effect = DuplicateCerealError("Duplicate cereal.")

    response = client.post("/api/cereals", json=request_body)

    assert response.status_code == 409
    assert response.json()["detail"] == "Duplicate cereal."


@pytest.mark.parametrize("exception", [
    InvalidManufacturerError,
    InvalidCerealTypeError
])
def test_create_invalid_reference(
    client, service, request_body, exception
):
    service.create.side_effect = exception("Invalid reference.")

    response = client.post("/api/cereals", json=request_body)

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid reference."


def test_create_invalid_body(client, service, request_body):
    request_body["calories"] = -1

    response = client.post("/api/cereals", json=request_body)

    assert response.status_code == 422

    service.create.assert_not_called()


def test_create_with_id(client, service, request_body):
    request_body["cereal_id"] = 999

    response = client.post("/api/cereals", json=request_body)

    assert response.status_code == 422

    service.create.assert_not_called()


def test_update(client, service, request_body, cereal_response):
    request_body["calories"] = 150
    cereal_response.calories = 150

    service.update.return_value = cereal_response

    response = client.put("/api/cereals/1", json=request_body)

    assert response.status_code == 200
    assert response.json() == cereal_response.model_dump(mode="json")

    service.update.assert_called_once_with(
        1, CerealRequest(**request_body)
    )


@pytest.mark.parametrize("exception, expected_status", [
    (CerealNotFoundError, 404),
    (DuplicateCerealError, 409),
    (InvalidManufacturerError, 422),
    (InvalidCerealTypeError, 422)
])
def test_update_error(
    client, service, request_body, exception, expected_status
):
    service.update.side_effect = exception("Update failed.")

    response = client.put("/api/cereals/1", json=request_body)

    assert response.status_code == expected_status
    assert response.json()["detail"] == "Update failed."


def test_update_invalid_body(client, service, request_body):
    request_body["calories"] = -1

    response = client.put("/api/cereals/1", json=request_body)

    assert response.status_code == 422

    service.update.assert_not_called()


def test_delete(client, service):
    service.delete.return_value = None

    response = client.delete("/api/cereals/1")

    assert response.status_code == 204
    assert response.content == b""

    service.delete.assert_called_once_with(1)


def test_delete_not_found(client, service):
    service.delete.side_effect = CerealNotFoundError(
        "Cereal 999 does not exist."
    )

    response = client.delete("/api/cereals/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Cereal 999 does not exist."


def test_delete_invalid_id(client, service):
    response = client.delete("/api/cereals/abc")

    assert response.status_code == 422

    service.delete.assert_not_called()


def test_get_all_with_filters(client, service):
    service.get_all.return_value = []

    response = client.get(
        "/api/cereals",
        params={
            "fat": "0",
            "calories_lte": "100",
            "sort": "rating",
            "order": "desc"
        }
    )

    assert response.status_code == 200
    assert response.json() == []

    service.get_all.assert_called_once_with({
        "fat": "0",
        "calories_lte": "100",
        "sort": "rating",
        "order": "desc"
    })


def test_get_all_invalid_filter(client, service):
    service.get_all.side_effect = InvalidFilterError(
        "Invalid value for calories: abc."
    )

    response = client.get(
        "/api/cereals",
        params={"calories": "abc"}
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Invalid value for calories: abc."
    }

    service.get_all.assert_called_once_with({
        "calories": "abc"
    })


@pytest.mark.parametrize(
    "filename, media_type",
    [
        ("Cheerios.jpg", "image/jpeg"),
        ("Frosted Flakes.png", "image/png")
    ]
)
def test_get_image(
    client, service, tmp_path, filename, media_type
):
    image = tmp_path / filename
    image_content = b"test-image-content"
    image.write_bytes(image_content)

    service.get_image.return_value = image

    response = client.get("/api/cereals/1/image")

    assert response.status_code == 200
    assert response.headers["content-type"] == media_type
    assert response.content == image_content

    service.get_image.assert_called_once_with(1)


def test_get_image_not_found(client, service):
    service.get_image.side_effect = CerealImageNotFoundError(
        "No image found for cereal 999999."
    )

    response = client.get("/api/cereals/999999/image")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "No image found for cereal 999999."
    }

    service.get_image.assert_called_once_with(999999)