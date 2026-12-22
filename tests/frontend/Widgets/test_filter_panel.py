from unittest.mock import patch

import pytest

from PySide6.QtCore import Qt

from frontend.Widgets.filter_panel import FilterPanel
from frontend.Widgets.filter_row import FilterRow


@pytest.fixture
def filter_panel(qtbot):
    widget = FilterPanel()
    qtbot.addWidget(widget)
    return widget


@pytest.fixture
def manufacturers():
    return [
        {"manufacturer_id": 1, "name": "Kelloggs"},
        {"manufacturer_id": 2, "name": "Nestle"}
    ]


@pytest.fixture
def cereal_types():
    return [
        {"cereal_type_id": 1, "name": "Cold"},
        {"cereal_type_id": 2, "name": "Hot"}
    ]


def add_filter(panel, field, operator, value):
    panel.add_filter()
    row = panel.filter_rows[-1]

    row.field.setCurrentIndex(
        row.field.findData(field)
    )
    row.operator.setCurrentIndex(
        row.operator.findData(operator)
    )
    row.value.setText(value)

    return row


def test_initial_state(filter_panel):
    assert filter_panel.manufacturer.currentData() is None
    assert filter_panel.cereal_type.currentData() is None
    assert filter_panel.sort_field.currentData() == "cereal_id"
    assert filter_panel.sort_order.currentData() == "asc"
    assert filter_panel.filter_rows == []


def test_set_manufacturers(filter_panel, manufacturers):
    filter_panel.set_manufacturers(manufacturers)

    assert filter_panel.manufacturer.count() == 3
    assert filter_panel.manufacturer.itemData(0) is None
    assert filter_panel.manufacturer.itemData(1) == 1
    assert filter_panel.manufacturer.itemText(1) == "Kelloggs"
    assert filter_panel.manufacturer.itemData(2) == 2


def test_replace_manufacturers(filter_panel, manufacturers):
    filter_panel.set_manufacturers(manufacturers)
    filter_panel.set_manufacturers(manufacturers)

    assert filter_panel.manufacturer.count() == 3


def test_set_cereal_types(filter_panel, cereal_types):
    filter_panel.set_cereal_types(cereal_types)

    assert filter_panel.cereal_type.count() == 3
    assert filter_panel.cereal_type.itemData(0) is None
    assert filter_panel.cereal_type.itemData(1) == 1
    assert filter_panel.cereal_type.itemText(1) == "Cold"
    assert filter_panel.cereal_type.itemData(2) == 2


def test_replace_cereal_types(filter_panel, cereal_types):
    filter_panel.set_cereal_types(cereal_types)
    filter_panel.set_cereal_types(cereal_types)

    assert filter_panel.cereal_type.count() == 3


def test_available_sort_fields(filter_panel):
    fields = [
        filter_panel.sort_field.itemData(index)
        for index in range(filter_panel.sort_field.count())
    ]

    assert fields == [
        "cereal_id",
        "manufacturer_name",
        "cereal_type_name",
        *FilterRow.FIELDS
    ]


def test_add_filter(filter_panel, qtbot):
    qtbot.mouseClick(
        filter_panel.add_button,
        Qt.MouseButton.LeftButton
    )

    assert len(filter_panel.filter_rows) == 1
    assert isinstance(filter_panel.filter_rows[0], FilterRow)
    assert filter_panel.advanced_layout.count() == 1


def test_remove_filter(filter_panel, qtbot):
    first = add_filter(filter_panel, "fat", "eq", "0")
    second = add_filter(filter_panel, "calories", "lte", "100")

    qtbot.mouseClick(
        first.remove_button,
        Qt.MouseButton.LeftButton
    )

    assert filter_panel.filter_rows == [second]
    assert filter_panel.advanced_layout.count() == 1


def test_default_params(filter_panel):
    assert filter_panel.get_params() == {
        "sort": "cereal_id",
        "order": "asc"
    }


def test_basic_filters(
    filter_panel, manufacturers, cereal_types
):
    filter_panel.set_manufacturers(manufacturers)
    filter_panel.set_cereal_types(cereal_types)

    filter_panel.manufacturer.setCurrentIndex(1)
    filter_panel.cereal_type.setCurrentIndex(2)

    assert filter_panel.get_params() == {
        "sort": "cereal_id",
        "order": "asc",
        "manufacturer_id": 1,
        "cereal_type_id": 2
    }


def test_sorting(filter_panel):
    filter_panel.sort_field.setCurrentIndex(
        filter_panel.sort_field.findData("rating")
    )
    filter_panel.sort_order.setCurrentIndex(
        filter_panel.sort_order.findData("desc")
    )

    assert filter_panel.get_params() == {
        "sort": "rating",
        "order": "desc"
    }


def test_multiple_advanced_filters(filter_panel):
    add_filter(filter_panel, "fat", "eq", "0")
    add_filter(filter_panel, "calories", "lte", "100")

    assert filter_panel.get_params() == {
        "sort": "cereal_id",
        "order": "asc",
        "fat_eq": "0",
        "calories_lte": "100"
    }


def test_same_field_different_operators(filter_panel):
    add_filter(filter_panel, "calories", "gte", "50")
    add_filter(filter_panel, "calories", "lte", "100")

    assert filter_panel.get_params() == {
        "sort": "cereal_id",
        "order": "asc",
        "calories_gte": "50",
        "calories_lte": "100"
    }


def test_empty_filter_ignored(filter_panel):
    add_filter(filter_panel, "name", "eq", "")
    add_filter(filter_panel, "fat", "eq", "0")

    assert filter_panel.get_params() == {
        "sort": "cereal_id",
        "order": "asc",
        "fat_eq": "0"
    }


def test_duplicate_filter(filter_panel):
    add_filter(filter_panel, "fat", "eq", "0")
    add_filter(filter_panel, "fat", "eq", "1")

    with pytest.raises(
        ValueError,
        match="Duplicate filter: fat_eq"
    ):
        filter_panel.get_params()


def test_apply_filters(filter_panel, qtbot):
    add_filter(filter_panel, "fat", "eq", "0")

    with qtbot.waitSignal(
        filter_panel.filters_applied,
        timeout=1000
    ) as signal:
        qtbot.mouseClick(
            filter_panel.apply_button,
            Qt.MouseButton.LeftButton
        )

    assert signal.args == [{
        "sort": "cereal_id",
        "order": "asc",
        "fat_eq": "0"
    }]


def test_apply_duplicate_filters(filter_panel, qtbot):
    add_filter(filter_panel, "fat", "eq", "0")
    add_filter(filter_panel, "fat", "eq", "1")

    with patch(
        "frontend.Widgets.filter_panel.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(
            filter_panel.filters_applied
        ):
            qtbot.mouseClick(
                filter_panel.apply_button,
                Qt.MouseButton.LeftButton
            )

    warning.assert_called_once_with(
        filter_panel,
        "Invalid filters",
        "Duplicate filter: fat_eq"
    )


def test_reset_filters(
    filter_panel, qtbot, manufacturers, cereal_types
):
    filter_panel.set_manufacturers(manufacturers)
    filter_panel.set_cereal_types(cereal_types)

    filter_panel.manufacturer.setCurrentIndex(1)
    filter_panel.cereal_type.setCurrentIndex(1)
    filter_panel.sort_field.setCurrentIndex(2)
    filter_panel.sort_order.setCurrentIndex(1)

    add_filter(filter_panel, "fat", "eq", "0")
    add_filter(filter_panel, "calories", "lte", "100")

    with qtbot.waitSignal(
        filter_panel.filters_applied,
        timeout=1000
    ) as signal:
        qtbot.mouseClick(
            filter_panel.reset_button,
            Qt.MouseButton.LeftButton
        )

    assert filter_panel.manufacturer.currentData() is None
    assert filter_panel.cereal_type.currentData() is None
    assert filter_panel.filter_rows == []
    assert filter_panel.advanced_layout.count() == 0

    assert signal.args == [{
        "sort": "cereal_id",
        "order": "asc"
    }]
