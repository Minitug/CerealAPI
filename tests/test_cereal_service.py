import pytest
import pyodbc
from unittest.mock import Mock

from backend.Models.cereal import Cereal
from backend.Repositories.cereal_repository import CerealRepository
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse
from backend.Services.cereal_service import CerealService
from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError
)


@pytest.fixture
def repository():
    repository = Mock(spec=CerealRepository)

    repository.get_manufacturer_ids.return_value = {"N": 4}
    repository.get_cereal_type_ids.return_value = {"C": 1}

    return repository


@pytest.fixture
def service(repository):
    return CerealService(repository)


@pytest.fixture
def cereal(cereal_data):
    return Cereal(**cereal_data, cereal_id=1)


@pytest.fixture
def cereal_request(cereal_data):
    return CerealRequest(**cereal_data)


def test_get_all(service, repository, cereal):
    repository.get_all.return_value = [cereal]

    result = service.get_all()

    assert len(result) == 1
    assert isinstance(result[0], CerealResponse)
    assert result[0].cereal_id == 1

    repository.get_all.assert_called_once()


def test_get_all_empty(service, repository):
    repository.get_all.return_value = []

    assert service.get_all() == []


def test_get_by_id(service, repository, cereal):
    repository.get_by_id.return_value = cereal

    result = service.get_by_id(1)

    assert isinstance(result, CerealResponse)
    assert result.cereal_id == 1

    repository.get_by_id.assert_called_once_with(1)


def test_get_by_id_not_found(service, repository):
    repository.get_by_id.return_value = None

    with pytest.raises(CerealNotFoundError):
        service.get_by_id(999)


def test_create(service, repository, cereal, cereal_request):
    repository.create.return_value = cereal

    result = service.create(cereal_request)

    assert isinstance(result, CerealResponse)
    assert result.cereal_id == 1

    repository.create.assert_called_once_with(
        Cereal(**cereal_request.model_dump())
    )


def test_create_duplicate(service, repository, cereal_request):
    repository.create.side_effect = pyodbc.IntegrityError(
        "UQ_Cereals_Manufacturer_Name"
    )

    with pytest.raises(DuplicateCerealError):
        service.create(cereal_request)


def test_create_invalid_manufacturer(
    service, repository, cereal_request
):
    cereal_request.manufacturer_id = 999

    with pytest.raises(InvalidManufacturerError):
        service.create(cereal_request)

    repository.create.assert_not_called()


def test_create_invalid_cereal_type(
    service, repository, cereal_request
):
    cereal_request.cereal_type_id = 999

    with pytest.raises(InvalidCerealTypeError):
        service.create(cereal_request)

    repository.create.assert_not_called()


def test_update(service, repository, cereal, cereal_request):
    cereal_request.calories = 150
    cereal.calories = 150

    repository.update.return_value = cereal

    result = service.update(1, cereal_request)

    assert isinstance(result, CerealResponse)
    assert result.cereal_id == 1
    assert result.calories == 150

    repository.update.assert_called_once_with(
        1, Cereal(**cereal_request.model_dump())
    )


def test_update_not_found(service, repository, cereal_request):
    repository.update.return_value = None

    with pytest.raises(CerealNotFoundError):
        service.update(999, cereal_request)


def test_update_duplicate(service, repository, cereal_request):
    repository.update.side_effect = pyodbc.IntegrityError(
        "UQ_Cereals_Manufacturer_Name"
    )

    with pytest.raises(DuplicateCerealError):
        service.update(1, cereal_request)


def test_update_invalid_manufacturer(
    service, repository, cereal_request
):
    cereal_request.manufacturer_id = 999

    with pytest.raises(InvalidManufacturerError):
        service.update(1, cereal_request)

    repository.update.assert_not_called()


def test_update_invalid_cereal_type(
    service, repository, cereal_request
):
    cereal_request.cereal_type_id = 999

    with pytest.raises(InvalidCerealTypeError):
        service.update(1, cereal_request)

    repository.update.assert_not_called()


def test_delete(service, repository):
    repository.delete.return_value = True

    assert service.delete(1) is None

    repository.delete.assert_called_once_with(1)


def test_delete_not_found(service, repository):
    repository.delete.return_value = False

    with pytest.raises(CerealNotFoundError):
        service.delete(999)