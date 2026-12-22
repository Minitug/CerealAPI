from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CerealBase(BaseModel):
    manufacturer_id: int = Field(gt=0)
    cereal_type_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=150)

    calories: int = Field(ge=0)
    protein: int = Field(ge=0)
    fat: int = Field(ge=0)
    sodium: int = Field(ge=0)

    fiber: Decimal = Field(ge=0, max_digits=6, decimal_places=2)
    carbohydrates: Decimal | None = Field(
        ge=0, max_digits=6, decimal_places=2
    )
    sugars: int | None = Field(ge=0)
    potassium: int | None = Field(ge=0)
    vitamins: int = Field(ge=0)

    shelf: int = Field(ge=1, le=3)
    weight: Decimal = Field(gt=0, max_digits=6, decimal_places=2)
    cups: Decimal = Field(gt=0, max_digits=6, decimal_places=2)
    rating: Decimal = Field(ge=0, max_digits=9, decimal_places=6)


class CerealRequest(CerealBase):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )


class CerealResponse(CerealBase):
    model_config = ConfigDict(from_attributes=True)

    cereal_id: int = Field(gt=0)
    manufacturer_name: str
    cereal_type_name: str
