import pytest
from unittest.mock import Mock
from fastapi.testclient import TestClient

from backend.main import app
from backend.Routers.manufacturer_router import get_manufacturer_service
from backend.Services.manufacturer_service import ManufacturerService
from backend.Schemas.manufacturer_schema import ManufacturerResponse


@pytest.fixture
def service():
    return Mock(spec=ManufacturerService)


@pytest.fixture
def client(service):
    app.dependency_overrides[get_manufacturer_service] = lambda: service

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_manufacturer_service, None)


def test_get_all(client, service):
    service.get_all.return_value = [
        ManufacturerResponse(
            manufacturer_id=4,
            code="N",
            name="Nabisco"
        )
    ]

    response = client.get("/api/manufacturers")

    assert response.status_code == 200
    assert response.json() == [
        {
            "manufacturer_id": 4,
            "code": "N",
            "name": "Nabisco"
        }
    ]

    service.get_all.assert_called_once_with()


def test_get_all_empty(client, service):
    service.get_all.return_value = []

    response = client.get("/api/manufacturers")

    assert response.status_code == 200
    assert response.json() == []

    service.get_all.assert_called_once_with()
