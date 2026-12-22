import pytest

from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QPixmap

from frontend.Widgets.cereal_details import CerealDetails


@pytest.fixture
def cereal_details(qtbot):
    widget = CerealDetails()
    qtbot.addWidget(widget)
    return widget


@pytest.fixture
def cereal():
    return {
        "cereal_id": 1,
        "name": "100% Bran",
        "manufacturer_name": "Nabisco",
        "cereal_type_name": "Cold",
        "calories": 70,
        "protein": 4,
        "fat": 1,
        "sodium": 130,
        "fiber": "10.00",
        "carbohydrates": "5.00",
        "sugars": 6,
        "potassium": 280,
        "vitamins": 25,
        "shelf": 3,
        "weight": "1.00",
        "cups": "0.33",
        "rating": "68.402973"
    }


@pytest.fixture
def image_data(qapp):
    pixmap = QPixmap(480, 400)
    pixmap.fill()

    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)

    assert pixmap.save(buffer, "PNG")

    buffer.close()

    return bytes(data)


def test_initial_state(cereal_details):
    assert cereal_details.title.text() == "Select a cereal"
    assert cereal_details.image.text() == "No image available"
    assert all(
        label.text() == "-"
        for label in cereal_details.labels.values()
    )


def test_available_fields(cereal_details):
    assert list(cereal_details.labels) == list(
        CerealDetails.FIELDS
    )


def test_set_cereal(cereal_details, cereal):
    cereal_details.set_cereal(cereal)

    assert cereal_details.title.text() == cereal["name"]

    for field, label in cereal_details.labels.items():
        assert label.text() == str(cereal[field])


@pytest.mark.parametrize(
    "field",
    ["carbohydrates", "sugars", "potassium"]
)
def test_nullable_fields(cereal_details, cereal, field):
    cereal[field] = None

    cereal_details.set_cereal(cereal)

    assert cereal_details.labels[field].text() == "N/A"


def test_missing_field(cereal_details, cereal):
    del cereal["calories"]

    cereal_details.set_cereal(cereal)

    assert cereal_details.labels["calories"].text() == "N/A"


def test_zero_value(cereal_details, cereal):
    cereal["fat"] = 0

    cereal_details.set_cereal(cereal)

    assert cereal_details.labels["fat"].text() == "0"


def test_replace_cereal(cereal_details, cereal):
    cereal_details.set_cereal(cereal)

    updated = {
        **cereal,
        "cereal_id": 2,
        "name": "Another cereal",
        "calories": 100,
        "potassium": None
    }

    cereal_details.set_cereal(updated)

    assert cereal_details.title.text() == "Another cereal"

    for field, label in cereal_details.labels.items():
        value = updated[field]
        expected = "N/A" if value is None else str(value)

        assert label.text() == expected


def test_set_image(cereal_details, image_data):
    cereal_details.set_image(image_data)

    pixmap = cereal_details.image.pixmap()

    assert not pixmap.isNull()
    assert cereal_details.image.text() == ""


def test_image_scaling(cereal_details, image_data):
    cereal_details.set_image(image_data)

    pixmap = cereal_details.image.pixmap()

    assert pixmap.width() == 240
    assert pixmap.height() == 200


@pytest.mark.parametrize(
    "data",
    [None, b"", b"invalid image data"]
)
def test_unavailable_image(cereal_details, data):
    cereal_details.set_image(data)

    assert cereal_details.image.text() == "No image available"
    assert cereal_details.image.pixmap().isNull()


def test_remove_existing_image(cereal_details, image_data):
    cereal_details.set_image(image_data)
    cereal_details.set_image(None)

    assert cereal_details.image.text() == "No image available"
    assert cereal_details.image.pixmap().isNull()


def test_clear(cereal_details, cereal, image_data):
    cereal_details.set_cereal(cereal)
    cereal_details.set_image(image_data)

    cereal_details.clear()

    assert cereal_details.title.text() == "Select a cereal"
    assert cereal_details.image.text() == "No image available"
    assert cereal_details.image.pixmap().isNull()

    assert all(
        label.text() == "-"
        for label in cereal_details.labels.values()
    )
