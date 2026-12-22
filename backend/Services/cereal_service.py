import pyodbc
from backend.Models.cereal import Cereal
from backend.Repositories.cereal_repository import CerealRepository
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse
from decimal import Decimal, InvalidOperation
from pathlib import Path
from backend.Services.exceptions import CerealImageNotFoundError

from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError,
    InvalidFilterError
)
from backend.Models.cereal_filter import (
    CerealFilter,
    FilterOperator,
    CerealSort,
    SortDirection
)

class CerealService:

    FILTER_FIELDS = {
    "cereal_id": int,
    "manufacturer_id": int,
    "cereal_type_id": int,
    "name": str,
    "calories": int,
    "protein": int,
    "fat": int,
    "sodium": int,
    "fiber": Decimal,
    "carbohydrates": Decimal,
    "sugars": int,
    "potassium": int,
    "vitamins": int,
    "shelf": int,
    "weight": Decimal,
    "cups": Decimal,
    "rating": Decimal,
    "manufacturer_name": str,
    "cereal_type_name": str
    }

    FILTER_OPERATORS = {
        "eq": FilterOperator.EQ,
        "ne": FilterOperator.NE,
        "gt": FilterOperator.GT,
        "gte": FilterOperator.GTE,
        "lt": FilterOperator.LT,
        "lte": FilterOperator.LTE
    }

    IMAGE_DIRECTORY = Path(__file__).resolve().parents[1] / "Assets" / "Cereals"

    def __init__(self, repository: CerealRepository):
        self.repository = repository

    def get_all(
        self,
        query_params: dict[str, str] | None = None
    ) -> list[CerealResponse]:

        params = dict(query_params or {})

        sort_field = params.pop("sort", "cereal_id")
        sort_order = params.pop("order", "asc")

        sorting = self._parse_sort(sort_field, sort_order)

        filters = [
            self._parse_filter(key, value)
            for key, value in params.items()
        ]

        cereals = self.repository.get_all(filters, sorting)

        return [
            CerealResponse.model_validate(cereal)
            for cereal in cereals
        ]

    def get_by_id(self, cereal_id: int) -> CerealResponse:
        cereal = self.repository.get_by_id(cereal_id)

        if cereal is None:
            raise CerealNotFoundError(
                f"Cereal {cereal_id} does not exist."
            )

        return CerealResponse.model_validate(cereal)

    def _validate_references(self, request: CerealRequest) -> None:
        manufacturer_ids = self.repository.get_manufacturer_ids()
        cereal_type_ids = self.repository.get_cereal_type_ids()

        if request.manufacturer_id not in manufacturer_ids.values():
            raise InvalidManufacturerError(
                f"Manufacturer {request.manufacturer_id} does not exist."
            )

        if request.cereal_type_id not in cereal_type_ids.values():
            raise InvalidCerealTypeError(
                f"Cereal type {request.cereal_type_id} does not exist."
            )

    def create(self, request: CerealRequest) -> CerealResponse:
        self._validate_references(request)

        cereal = Cereal(**request.model_dump())

        try:
            created_cereal = self.repository.create(cereal)

        except pyodbc.IntegrityError as error:
            if "UQ_Cereals_Manufacturer_Name" in str(error):
                raise DuplicateCerealError(
                    "A cereal with this manufacturer and name already exists."
                ) from error

            raise

        return CerealResponse.model_validate(created_cereal)

    def update(
        self, cereal_id: int, request: CerealRequest
    ) -> CerealResponse:
        self._validate_references(request)

        cereal = Cereal(**request.model_dump())

        try:
            updated_cereal = self.repository.update(cereal_id, cereal)

        except pyodbc.IntegrityError as error:
            if "UQ_Cereals_Manufacturer_Name" in str(error):
                raise DuplicateCerealError(
                    "A cereal with this manufacturer and name already exists."
                ) from error

            raise

        if updated_cereal is None:
            raise CerealNotFoundError(
                f"Cereal {cereal_id} does not exist."
            )

        return CerealResponse.model_validate(updated_cereal)

    def delete(self, cereal_id: int) -> None:
        if not self.repository.delete(cereal_id):
            raise CerealNotFoundError(
                f"Cereal {cereal_id} does not exist."
            )

    def _parse_filter(self, key: str, value: str) -> CerealFilter:
        field = key
        operator = FilterOperator.EQ

        if key not in self.FILTER_FIELDS:
            field, _, suffix = key.rpartition("_")

            if suffix not in self.FILTER_OPERATORS:
                raise InvalidFilterError(
                    f"Invalid filter: {key}."
                )

            operator = self.FILTER_OPERATORS[suffix]

        if field not in self.FILTER_FIELDS:
            raise InvalidFilterError(
                f"Unknown filter field: {field}."
            )

        field_type = self.FILTER_FIELDS[field]

        if field_type is str and operator not in (
            FilterOperator.EQ,
            FilterOperator.NE
        ):
            raise InvalidFilterError(
                f"Operator {operator.value} is not supported for {field}."
            )

        try:
            converted_value = field_type(value)

            if isinstance(converted_value, Decimal):
                if not converted_value.is_finite():
                    raise ValueError("Non-finite decimal.")

            if isinstance(converted_value, int):
                if not -2147483648 <= converted_value <= 2147483647:
                    raise ValueError("Integer outside SQL Server INT range.")

        except (ValueError, InvalidOperation) as error:
            raise InvalidFilterError(
                f"Invalid value for {field}: {value}."
            ) from error

        return CerealFilter(field, operator, converted_value)

    def _parse_sort(self, field: str, order: str) -> CerealSort:
        if field not in self.FILTER_FIELDS:
            raise InvalidFilterError(
                f"Unknown sorting field: {field}."
            )

        try:
            direction = SortDirection(order.upper())

        except ValueError as error:
            raise InvalidFilterError(
                f"Invalid sorting direction: {order}."
            ) from error

        return CerealSort(field, direction)

    def get_image(self, cereal_id: int) -> Path:
        filename = self.repository.get_image_filename(cereal_id)

        if filename is None:
            raise CerealImageNotFoundError(
                f"No image found for cereal {cereal_id}."
            )

        directory = self.IMAGE_DIRECTORY.resolve()
        image_path = (directory / filename).resolve()

        if image_path.parent != directory or not image_path.is_file():
            raise CerealImageNotFoundError(
                f"No image found for cereal {cereal_id}."
            )

        return image_path
