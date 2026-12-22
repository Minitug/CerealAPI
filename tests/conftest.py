import pytest
from decimal import Decimal


@pytest.fixture
def cereal_data():
    return {
        "manufacturer_id": 4,
        "cereal_type_id": 1,
        "name": "Test Cereal",
        "calories": 100,
        "protein": 4,
        "fat": 1,
        "sodium": 130,
        "fiber": Decimal("10.00"),
        "carbohydrates": Decimal("5.00"),
        "sugars": 6,
        "potassium": 280,
        "vitamins": 25,
        "shelf": 3,
        "weight": Decimal("1.00"),
        "cups": Decimal("0.33"),
        "rating": Decimal("68.402973")
    }
