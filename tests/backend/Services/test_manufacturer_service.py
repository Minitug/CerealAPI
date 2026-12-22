from unittest.mock import Mock

from backend.Models.manufacturer import Manufacturer
from backend.Repositories.manufacturer_repository import ManufacturerRepository
from backend.Schemas.manufacturer_schema import ManufacturerResponse
from backend.Services.manufacturer_service import ManufacturerService


def test_get_all():
    repository = Mock(spec=ManufacturerRepository)
    repository.get_all.return_value = [
        Manufacturer(manufacturer_id=4, code="N", name="Nabisco")
    ]

    service = ManufacturerService(repository)

    results = service.get_all()

    assert results == [
        ManufacturerResponse(
            manufacturer_id=4,
            code="N",
            name="Nabisco"
        )
    ]

    repository.get_all.assert_called_once_with()


def test_get_all_empty():
    repository = Mock(spec=ManufacturerRepository)
    repository.get_all.return_value = []

    service = ManufacturerService(repository)

    assert service.get_all() == []

    repository.get_all.assert_called_once_with()
