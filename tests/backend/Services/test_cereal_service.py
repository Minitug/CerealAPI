import pytest
import pyodbc
from unittest.mock import Mock
from decimal import Decimal
from backend.Services.exceptions import CerealImageNotFoundError
from backend.Models.cereal import Cereal
from backend.Repositories.cereal_repository import CerealRepository
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse
from backend.Services.cereal_service import CerealService
from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError,
    InvalidFilterError
)
from backend.Models.cereal_filter import (
    CerealFilter,
    CerealSort,
    FilterOperator,
    SortDirection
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
    return Cereal(
        **cereal_data,
        cereal_id=1,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )


@pytest.fixture
def cereal_request(cereal_data):
    return CerealRequest(**cereal_data)


def test_get_all(service, repository, cereal):
    repository.get_all.return_value = [cereal]

    results = service.get_all()

    assert len(results) == 1
    assert results[0].cereal_id == cereal.cereal_id
    assert results[0].name == cereal.name
    assert results[0].manufacturer_name == "Nabisco"
    assert results[0].cereal_type_name == "Cold"

    repository.get_all.assert_called_once_with([], CerealSort())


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
    assert result.manufacturer_name == "Nabisco"
    assert result.cereal_type_name == "Cold"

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
    assert result.manufacturer_name == "Nabisco"
    assert result.cereal_type_name == "Cold"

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

def test_get_all_with_filters_and_sorting(service, repository):
    repository.get_all.return_value = []

    service.get_all({
        "fat": "0",
        "calories_lte": "100",
        "sort": "rating",
        "order": "desc"
    })

    repository.get_all.assert_called_once_with(
        [
            CerealFilter("fat", FilterOperator.EQ, 0),
            CerealFilter("calories", FilterOperator.LTE, 100)
        ],
        CerealSort("rating", SortDirection.DESC)
    )


@pytest.mark.parametrize(
    "key, operator",
    [
        ("calories", FilterOperator.EQ),
        ("calories_eq", FilterOperator.EQ),
        ("calories_ne", FilterOperator.NE),
        ("calories_gt", FilterOperator.GT),
        ("calories_gte", FilterOperator.GTE),
        ("calories_lt", FilterOperator.LT),
        ("calories_lte", FilterOperator.LTE)
    ]
)
def test_get_all_filter_operators(
    service, repository, key, operator
):
    repository.get_all.return_value = []

    service.get_all({key: "100"})

    repository.get_all.assert_called_once_with(
        [CerealFilter("calories", operator, 100)],
        CerealSort()
    )


@pytest.mark.parametrize(
    "key, value, expected_filter",
    [
        (
            "manufacturer_id",
            "4",
            CerealFilter("manufacturer_id", FilterOperator.EQ, 4)
        ),
        (
            "manufacturer_id_ne",
            "4",
            CerealFilter("manufacturer_id", FilterOperator.NE, 4)
        ),
        (
            "fiber_gte",
            "2.5",
            CerealFilter("fiber", FilterOperator.GTE, Decimal("2.5"))
        ),
        (
            "name",
            "Corn Flakes",
            CerealFilter("name", FilterOperator.EQ, "Corn Flakes")
        ),
        (
            "manufacturer_name",
            "Nabisco",
            CerealFilter("manufacturer_name", FilterOperator.EQ, "Nabisco")
        ),
        (
            "cereal_type_name",
            "Cold",
            CerealFilter("cereal_type_name", FilterOperator.EQ, "Cold")
        ),
        (
            "manufacturer_name_ne",
            "Kelloggs",
            CerealFilter("manufacturer_name", FilterOperator.NE, "Kelloggs")
        )
    ]
)
def test_get_all_filter_types(
    service, repository, key, value, expected_filter
):
    repository.get_all.return_value = []

    service.get_all({key: value})

    repository.get_all.assert_called_once_with(
        [expected_filter],
        CerealSort()
    )


@pytest.mark.parametrize(
    "query_params",
    [
        {"colour": "red"},
        {"colour_eq": "red"},
        {"calories_invalid": "100"},
        {"calories": "abc"},
        {"calories": "2.5"},
        {"calories": "2147483648"},
        {"fiber": "abc"},
        {"fiber": "NaN"},
        {"fiber": "Infinity"},
        {"name_gt": "Corn Flakes"},
        {"sort": "colour"},
        {"order": "sideways"},
        {"manufacturer_name_gt": "Nabisco"},
        {"cereal_type_name_lt": "Cold"}
    ]
)
def test_get_all_invalid_filters(
    service, repository, query_params
):
    with pytest.raises(InvalidFilterError):
        service.get_all(query_params)

    repository.get_all.assert_not_called()


@pytest.mark.parametrize(
    "query_params",
    [
        {"fat; DROP TABLE Cereals; --": "0"},
        {"sort": "rating; DROP TABLE Cereals; --"},
        {"order": "DESC; DROP TABLE Cereals; --"},
        {"calories": "0 OR 1=1"}
    ]
)
def test_get_all_rejects_sql_injection(
    service, repository, query_params
):
    with pytest.raises(InvalidFilterError):
        service.get_all(query_params)

    repository.get_all.assert_not_called()


def test_get_all_accepts_parameterised_text(service, repository):
    repository.get_all.return_value = []

    value = "' OR 1=1 --"

    service.get_all({"name": value})

    repository.get_all.assert_called_once_with(
        [CerealFilter("name", FilterOperator.EQ, value)],
        CerealSort()
    )

@pytest.mark.parametrize(
    "field",
    ["manufacturer_name", "cereal_type_name"]
)
def test_get_all_sort_by_lookup_name(service, repository, field):
    repository.get_all.return_value = []

    service.get_all({
        "sort": field,
        "order": "desc"
    })

    repository.get_all.assert_called_once_with(
        [],
        CerealSort(field, SortDirection.DESC)
    )


def test_get_image(service, repository, tmp_path, monkeypatch):
    monkeypatch.setattr(service, "IMAGE_DIRECTORY", tmp_path)

    image = tmp_path / "Cheerios.jpg"
    image.touch()

    repository.get_image_filename.return_value = image.name

    result = service.get_image(1)

    assert result == image.resolve()
    repository.get_image_filename.assert_called_once_with(1)


def test_get_image_without_filename(service, repository):
    repository.get_image_filename.return_value = None

    with pytest.raises(CerealImageNotFoundError):
        service.get_image(1)


def test_get_image_missing_file(
    service, repository, tmp_path, monkeypatch
):
    monkeypatch.setattr(service, "IMAGE_DIRECTORY", tmp_path)

    repository.get_image_filename.return_value = "missing.jpg"

    with pytest.raises(CerealImageNotFoundError):
        service.get_image(1)


def test_get_image_path_traversal(
    service, repository, tmp_path, monkeypatch
):
    directory = tmp_path / "Cereals"
    directory.mkdir()

    outside_file = tmp_path / "outside.jpg"
    outside_file.touch()

    monkeypatch.setattr(service, "IMAGE_DIRECTORY", directory)

    repository.get_image_filename.return_value = "../outside.jpg"

    with pytest.raises(CerealImageNotFoundError):
        service.get_image(1)


def test_get_image_path_is_directory(
    service, repository, tmp_path, monkeypatch
):
    monkeypatch.setattr(service, "IMAGE_DIRECTORY", tmp_path)

    (tmp_path / "Cheerios.jpg").mkdir()

    repository.get_image_filename.return_value = "Cheerios.jpg"

    with pytest.raises(CerealImageNotFoundError):
        service.get_image(1)


def test_create_integrity_error(
    service, repository, cereal_request
):
    error = pyodbc.IntegrityError("Unexpected constraint violation")
    repository.create.side_effect = error

    with pytest.raises(pyodbc.IntegrityError) as exc_info:
        service.create(cereal_request)

    assert exc_info.value is error


def test_update_integrity_error(
    service, repository, cereal_request
):
    error = pyodbc.IntegrityError("Unexpected constraint violation")
    repository.update.side_effect = error

    with pytest.raises(pyodbc.IntegrityError) as exc_info:
        service.update(1, cereal_request)

    assert exc_info.value is error
