from fastapi import APIRouter, Depends

from backend.Repositories.cereal_type_repository import CerealTypeRepository
from backend.Services.cereal_type_service import CerealTypeService
from backend.Schemas.cereal_type_schema import CerealTypeResponse


router = APIRouter(prefix="/api/cereal-types", tags=["Cereal Types"])


def get_cereal_type_service() -> CerealTypeService:
    return CerealTypeService(CerealTypeRepository())


@router.get("", response_model=list[CerealTypeResponse])
def get_all(
    service: CerealTypeService = Depends(get_cereal_type_service)
):
    return service.get_all()
