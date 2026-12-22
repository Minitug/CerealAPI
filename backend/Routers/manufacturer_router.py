from fastapi import APIRouter, Depends

from backend.Repositories.manufacturer_repository import ManufacturerRepository
from backend.Services.manufacturer_service import ManufacturerService
from backend.Schemas.manufacturer_schema import ManufacturerResponse


router = APIRouter(prefix="/api/manufacturers", tags=["Manufacturers"])


def get_manufacturer_service() -> ManufacturerService:
    return ManufacturerService(ManufacturerRepository())


@router.get("", response_model=list[ManufacturerResponse])
def get_all(
    service: ManufacturerService = Depends(get_manufacturer_service)
):
    return service.get_all()
