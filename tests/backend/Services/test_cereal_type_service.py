from unittest.mock import Mock

from backend.Models.cereal_type import CerealType
from backend.Repositories.cereal_type_repository import CerealTypeRepository
from backend.Schemas.cereal_type_schema import CerealTypeResponse
from backend.Services.cereal_type_service import CerealTypeService


def test_get_all():
    repository = Mock(spec=CerealTypeRepository)
    repository.get_all.return_value = [
        CerealType(cereal_type_id=1, code="C", name="Cold")
    ]

    service = CerealTypeService(repository)

    results = service.get_all()

    assert results == [
        CerealTypeResponse(
            cereal_type_id=1,
            code="C",
            name="Cold"
        )
    ]

    repository.get_all.assert_called_once_with()


def test_get_all_empty():
    repository = Mock(spec=CerealTypeRepository)
    repository.get_all.return_value = []

    service = CerealTypeService(repository)

    assert service.get_all() == []

    repository.get_all.assert_called_once_with()
