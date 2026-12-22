from pydantic import BaseModel, ConfigDict, Field


class CerealTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cereal_type_id: int = Field(gt=0)
    code: str
    name: str
