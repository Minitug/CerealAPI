import pyodbc
from backend.Models.cereal import Cereal
from backend.Repositories.cereal_repository import CerealRepository
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse

from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError
)


class CerealService:

    def __init__(self, repository: CerealRepository):
        self.repository = repository

    def get_all(self) -> list[CerealResponse]:
        cereals = self.repository.get_all()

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