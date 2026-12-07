from fastapi import APIRouter, Depends, HTTPException, status

from backend.Repositories.cereal_repository import CerealRepository
from backend.Services.cereal_service import CerealService
from backend.Services.exceptions import CerealNotFoundError
from backend.Schemas.cereal_schema import CerealResponse

from backend.Schemas.cereal_schema import CerealRequest, CerealResponse

from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidManufacturerError,
    InvalidCerealTypeError
)

router = APIRouter(
    prefix="/api/cereals",
    tags=["Cereals"]
)


def get_cereal_service() -> CerealService:
    return CerealService(CerealRepository())


@router.get("", response_model=list[CerealResponse])
def get_all(
    service: CerealService = Depends(get_cereal_service)
):
    return service.get_all()


@router.get("/{cereal_id}", response_model=CerealResponse)
def get_by_id(
    cereal_id: int,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        return service.get_by_id(cereal_id)

    except CerealNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        ) from error
    

@router.post(
    "",
    response_model=CerealResponse,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: CerealRequest,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        return service.create(request)

    except DuplicateCerealError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        ) from error

    except (InvalidManufacturerError, InvalidCerealTypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error)
        ) from error


@router.put("/{cereal_id}", response_model=CerealResponse)
def update(
    cereal_id: int,
    request: CerealRequest,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        return service.update(cereal_id, request)

    except CerealNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        ) from error

    except DuplicateCerealError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        ) from error

    except (InvalidManufacturerError, InvalidCerealTypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error)
        ) from error


@router.delete(
    "/{cereal_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete(
    cereal_id: int,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        service.delete(cereal_id)

    except CerealNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        ) from error