from backend.Repositories.cereal_type_repository import CerealTypeRepository
from backend.Schemas.cereal_type_schema import CerealTypeResponse


class CerealTypeService:

    def __init__(self, repository: CerealTypeRepository):
        self.repository = repository

    def get_all(self) -> list[CerealTypeResponse]:
        cereal_types = self.repository.get_all()

        return [
            CerealTypeResponse.model_validate(cereal_type)
            for cereal_type in cereal_types
        ]
