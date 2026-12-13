from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from backend.Services.exceptions import CerealImageNotFoundError
from backend.Repositories.cereal_repository import CerealRepository
from backend.Services.cereal_service import CerealService
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse
from backend.Dependencies.auth import require_authentication

from backend.Services.exceptions import (
    CerealNotFoundError,
    DuplicateCerealError,
    InvalidFilterError,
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
    request: Request,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        query_params = dict(request.query_params)

        return service.get_all(query_params)

    except InvalidFilterError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error)
        ) from error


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


@router.get("/{cereal_id}/image", response_class=FileResponse)
def get_image(
    cereal_id: int,
    service: CerealService = Depends(get_cereal_service)
):
    try:
        image_path = service.get_image(cereal_id)
        return FileResponse(image_path)

    except CerealImageNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        ) from error
    

@router.post(
    "",
    response_model=CerealResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_authentication)]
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


@router.put(
    "/{cereal_id}",
    response_model=CerealResponse,
    dependencies=[Depends(require_authentication)]
)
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
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_authentication)]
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