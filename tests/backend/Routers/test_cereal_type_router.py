import pytest
from unittest.mock import Mock
from fastapi.testclient import TestClient

from backend.main import app
from backend.Routers.cereal_type_router import get_cereal_type_service
from backend.Services.cereal_type_service import CerealTypeService
from backend.Schemas.cereal_type_schema import CerealTypeResponse


@pytest.fixture
def service():
    return Mock(spec=CerealTypeService)


@pytest.fixture
def client(service):
    app.dependency_overrides[get_cereal_type_service] = lambda: service

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_cereal_type_service, None)


def test_get_all(client, service):
    service.get_all.return_value = [
        CerealTypeResponse(
            cereal_type_id=1,
            code="C",
            name="Cold"
        )
    ]

    response = client.get("/api/cereal-types")

    assert response.status_code == 200
    assert response.json() == [
        {
            "cereal_type_id": 1,
            "code": "C",
            "name": "Cold"
        }
    ]

    service.get_all.assert_called_once_with()


def test_get_all_empty(client, service):
    service.get_all.return_value = []

    response = client.get("/api/cereal-types")

    assert response.status_code == 200
    assert response.json() == []

    service.get_all.assert_called_once_with()
