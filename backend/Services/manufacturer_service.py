from backend.Repositories.manufacturer_repository import ManufacturerRepository
from backend.Schemas.manufacturer_schema import ManufacturerResponse


class ManufacturerService:

    def __init__(self, repository: ManufacturerRepository):
        self.repository = repository

    def get_all(self) -> list[ManufacturerResponse]:
        manufacturers = self.repository.get_all()

        return [
            ManufacturerResponse.model_validate(manufacturer)
            for manufacturer in manufacturers
        ]
