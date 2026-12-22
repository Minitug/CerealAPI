import pytest

from PySide6.QtCore import Qt

from frontend.Widgets.filter_row import FilterRow


@pytest.fixture
def filter_row(qtbot):
    widget = FilterRow()
    qtbot.addWidget(widget)
    return widget


def test_initial_state(filter_row):
    assert filter_row.field.currentData() == "name"
    assert filter_row.operator.currentData() == "eq"
    assert filter_row.value.text() == ""


def test_available_fields(filter_row):
    fields = [
        filter_row.field.itemData(index)
        for index in range(filter_row.field.count())
    ]

    assert fields == list(FilterRow.FIELDS)


def test_name_operators(filter_row):
    operators = [
        filter_row.operator.itemData(index)
        for index in range(filter_row.operator.count())
    ]

    assert operators == ["eq", "ne"]


@pytest.mark.parametrize(
    "field",
    [field for field in FilterRow.FIELDS if field != "name"]
)
def test_numeric_operators(filter_row, field):
    filter_row.field.setCurrentIndex(
        filter_row.field.findData(field)
    )

    operators = [
        filter_row.operator.itemData(index)
        for index in range(filter_row.operator.count())
    ]

    assert operators == list(FilterRow.OPERATORS)


def test_switch_back_to_name(filter_row):
    filter_row.field.setCurrentIndex(
        filter_row.field.findData("calories")
    )

    filter_row.operator.setCurrentIndex(
        filter_row.operator.findData("gte")
    )

    filter_row.field.setCurrentIndex(
        filter_row.field.findData("name")
    )

    assert filter_row.operator.count() == 2
    assert filter_row.operator.currentData() == "eq"


@pytest.mark.parametrize("value", ["", " ", "   "])
def test_empty_filter(filter_row, value):
    filter_row.value.setText(value)

    assert filter_row.get_filter() is None


@pytest.mark.parametrize(
    "field,operator,value,expected",
    [
        ("name", "eq", "Corn Flakes", ("name_eq", "Corn Flakes")),
        ("name", "ne", "Bran", ("name_ne", "Bran")),
        ("calories", "lte", "100", ("calories_lte", "100")),
        ("fat", "eq", "0", ("fat_eq", "0")),
        ("rating", "gte", "50.5", ("rating_gte", "50.5")),
        ("protein", "gt", " 5 ", ("protein_gt", "5"))
    ]
)
def test_get_filter(
    filter_row, field, operator, value, expected
):
    filter_row.field.setCurrentIndex(
        filter_row.field.findData(field)
    )

    filter_row.operator.setCurrentIndex(
        filter_row.operator.findData(operator)
    )

    filter_row.value.setText(value)

    assert filter_row.get_filter() == expected


def test_remove_requested(filter_row, qtbot):
    with qtbot.waitSignal(
        filter_row.remove_requested,
        timeout=1000
    ) as signal:
        qtbot.mouseClick(
            filter_row.remove_button,
            Qt.MouseButton.LeftButton
        )

    assert signal.args == [filter_row]
