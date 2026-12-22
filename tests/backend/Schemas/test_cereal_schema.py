import pytest
from decimal import Decimal
from pydantic import ValidationError

from backend.Models.cereal import Cereal
from backend.Schemas.cereal_schema import CerealRequest, CerealResponse


def test_valid_request(cereal_data):
    request = CerealRequest(**cereal_data)

    assert request.model_dump() == cereal_data


def test_nullable_fields(cereal_data):
    cereal_data["carbohydrates"] = None
    cereal_data["sugars"] = None
    cereal_data["potassium"] = None

    request = CerealRequest(**cereal_data)

    assert request.carbohydrates is None
    assert request.sugars is None
    assert request.potassium is None


def test_name_whitespace(cereal_data):
    cereal_data["name"] = "  Test Cereal  "

    request = CerealRequest(**cereal_data)

    assert request.name == "Test Cereal"


@pytest.mark.parametrize("field, value", [
    ("manufacturer_id", 0),
    ("cereal_type_id", 0),
    ("name", ""),
    ("name", "   "),
    ("name", "a" * 151),
    ("calories", -1),
    ("protein", -1),
    ("fat", -1),
    ("sodium", -1),
    ("fiber", -1),
    ("carbohydrates", -1),
    ("sugars", -1),
    ("potassium", -1),
    ("vitamins", -1),
    ("shelf", 0),
    ("shelf", 4),
    ("weight", 0),
    ("cups", 0),
    ("rating", -1),
    ("fiber", Decimal("1.123")),
    ("rating", Decimal("1.1234567")),
    ("cereal_id", 999),
    ("manufacturer_name", "Nabisco"),
    ("cereal_type_name", "Cold")
])
def test_invalid_request(cereal_data, field, value):
    cereal_data[field] = value

    with pytest.raises(ValidationError) as error:
        CerealRequest(**cereal_data)

    assert any(
        item["loc"] == (field,)
        for item in error.value.errors()
    )


def test_response_from_model(cereal_data):
    cereal = Cereal(
        **cereal_data,
        cereal_id=1,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )

    response = CerealResponse.model_validate(cereal)

    assert response.cereal_id == 1
    assert response.manufacturer_name == "Nabisco"
    assert response.cereal_type_name == "Cold"

    assert response.model_dump(
        exclude={"cereal_id", "manufacturer_name", "cereal_type_name"}
    ) == cereal_data


def test_response_without_id(cereal_data):
    cereal = Cereal(
        **cereal_data,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )

    with pytest.raises(ValidationError):
        CerealResponse.model_validate(cereal)


def test_response_without_id(cereal_data):
    cereal = Cereal(**cereal_data)

    with pytest.raises(ValidationError):
        CerealResponse.model_validate(cereal)


def test_missing_required_field(cereal_data):
    del cereal_data["name"]

    with pytest.raises(ValidationError):
        CerealRequest(**cereal_data)
