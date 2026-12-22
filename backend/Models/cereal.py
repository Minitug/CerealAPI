from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Cereal:
    manufacturer_id: int
    cereal_type_id: int
    name: str

    calories: int
    protein: int
    fat: int
    sodium: int
    fiber: Decimal
    carbohydrates: Decimal | None
    sugars: int | None
    potassium: int | None
    vitamins: int

    shelf: int
    weight: Decimal
    cups: Decimal
    rating: Decimal

    cereal_id: int | None = None
    manufacturer_name: str | None = None
    cereal_type_name: str | None = None
