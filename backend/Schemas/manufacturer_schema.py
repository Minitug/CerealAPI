from pydantic import BaseModel, ConfigDict, Field


class ManufacturerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    manufacturer_id: int = Field(gt=0)
    code: str
    name: str
