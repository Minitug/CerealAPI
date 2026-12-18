from unittest.mock import patch

import pytest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox

from frontend.Widgets.cereal_editor import CerealEditor


@pytest.fixture
def manufacturers():
    return [
        {"manufacturer_id": 1, "name": "Kelloggs"},
        {"manufacturer_id": 2, "name": "Nabisco"}
    ]


@pytest.fixture
def cereal_types():
    return [
        {"cereal_type_id": 1, "name": "Cold"},
        {"cereal_type_id": 2, "name": "Hot"}
    ]


@pytest.fixture
def cereal():
    return {
        "name": "100% Bran",
        "manufacturer_id": 2,
        "cereal_type_id": 1,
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
def cereal_editor(qtbot, manufacturers, cereal_types):
    dialog = CerealEditor(manufacturers, cereal_types)
    qtbot.addWidget(dialog)
    return dialog


def test_initial_state(cereal_editor):
    assert cereal_editor.windowTitle() == "Create cereal"
    assert cereal_editor.name.text() == ""
    assert cereal_editor.manufacturer.currentData() == 1
    assert cereal_editor.cereal_type.currentData() == 1


def test_available_fields(cereal_editor):
    assert set(cereal_editor.fields) == {
        *CerealEditor.INTEGER_FIELDS,
        *CerealEditor.DECIMAL_FIELDS
    }


def test_manufacturers(cereal_editor):
    assert cereal_editor.manufacturer.count() == 2
    assert cereal_editor.manufacturer.itemText(0) == "Kelloggs"
    assert cereal_editor.manufacturer.itemData(0) == 1
    assert cereal_editor.manufacturer.itemText(1) == "Nabisco"
    assert cereal_editor.manufacturer.itemData(1) == 2


def test_cereal_types(cereal_editor):
    assert cereal_editor.cereal_type.count() == 2
    assert cereal_editor.cereal_type.itemText(0) == "Cold"
    assert cereal_editor.cereal_type.itemData(0) == 1
    assert cereal_editor.cereal_type.itemText(1) == "Hot"
    assert cereal_editor.cereal_type.itemData(1) == 2


@pytest.mark.parametrize(
    "field",
    [
        *CerealEditor.INTEGER_FIELDS,
        *CerealEditor.DECIMAL_FIELDS
    ]
)
def test_default_values(cereal_editor, field):
    widget = cereal_editor.fields[field]

    if field in CerealEditor.NULLABLE_FIELDS:
        assert widget.text() == ""
        assert widget.placeholderText() == "Optional"
    else:
        assert widget.text() == CerealEditor.DEFAULT_VALUES.get(
            field, "0"
        )


def test_edit_mode(qtbot, manufacturers, cereal_types, cereal):
    dialog = CerealEditor(
        manufacturers,
        cereal_types,
        cereal=cereal
    )
    qtbot.addWidget(dialog)

    assert dialog.windowTitle() == "Edit cereal"
    assert dialog.get_data() == cereal


def test_set_cereal(cereal_editor, cereal):
    cereal_editor.set_cereal(cereal)

    assert cereal_editor.name.text() == cereal["name"]
    assert cereal_editor.manufacturer.currentData() == 2
    assert cereal_editor.cereal_type.currentData() == 1

    for field, widget in cereal_editor.fields.items():
        assert widget.text() == str(cereal[field])


@pytest.mark.parametrize(
    "field",
    sorted(CerealEditor.NULLABLE_FIELDS)
)
def test_nullable_fields(cereal_editor, cereal, field):
    cereal[field] = None

    cereal_editor.set_cereal(cereal)

    assert cereal_editor.fields[field].text() == ""
    assert cereal_editor.get_data()[field] is None


def test_get_data(cereal_editor, cereal):
    cereal_editor.set_cereal(cereal)

    assert cereal_editor.get_data() == cereal


@pytest.mark.parametrize(
    "field",
    list(CerealEditor.INTEGER_FIELDS)
)
def test_integer_conversion(cereal_editor, field):
    cereal_editor.fields[field].setText("10")

    value = cereal_editor.get_data()[field]

    assert value == 10
    assert isinstance(value, int)


@pytest.mark.parametrize(
    "field",
    list(CerealEditor.DECIMAL_FIELDS)
)
def test_decimal_preservation(cereal_editor, field):
    cereal_editor.fields[field].setText("1.250")

    value = cereal_editor.get_data()[field]

    assert value == "1.250"
    assert isinstance(value, str)


def test_whitespace_trimmed(cereal_editor):
    cereal_editor.name.setText("  Test cereal  ")
    cereal_editor.fields["calories"].setText("  100  ")
    cereal_editor.fields["fiber"].setText("  2.50  ")
    cereal_editor.fields["sugars"].setText("   ")

    data = cereal_editor.get_data()

    assert data["name"] == "Test cereal"
    assert data["calories"] == 100
    assert data["fiber"] == "2.50"
    assert data["sugars"] is None


def test_valid_input(cereal_editor, cereal, qtbot):
    cereal_editor.set_cereal(cereal)

    cereal_editor.show()

    save_button = cereal_editor.buttons.button(
        QDialogButtonBox.StandardButton.Save
    )

    try:
        with qtbot.waitSignal(
            cereal_editor.save_requested,
            timeout=1000
        ) as signal:
            qtbot.mouseClick(
                save_button,
                Qt.MouseButton.LeftButton
            )

        assert signal.args == [cereal]
        assert cereal_editor.loading
        assert cereal_editor.isVisible()
        assert not save_button.isEnabled()

    finally:
        cereal_editor.set_loading(False)


@pytest.mark.parametrize("name", ["", "   "])
def test_missing_name(cereal_editor, qtbot, name):
    cereal_editor.name.setText(name)

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once_with(
        cereal_editor,
        "Invalid input",
        "Name is required."
    )


@pytest.mark.parametrize(
    "field,message",
    [
        ("manufacturer", "Select a manufacturer."),
        ("cereal_type", "Select a cereal type.")
    ]
)
def test_missing_lookup(cereal_editor, qtbot, field, message):
    cereal_editor.name.setText("Test cereal")
    getattr(cereal_editor, field).setCurrentIndex(-1)

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once_with(
        cereal_editor,
        "Invalid input",
        message
    )


@pytest.mark.parametrize(
    "value",
    ["", "abc", "1.5"]
)
def test_invalid_integer(cereal_editor, qtbot, value):
    cereal_editor.name.setText("Test cereal")
    cereal_editor.fields["calories"].setText(value)

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once()


@pytest.mark.parametrize("value", ["", "abc"])
def test_invalid_decimal(cereal_editor, qtbot, value):
    cereal_editor.name.setText("Test cereal")
    cereal_editor.fields["fiber"].setText(value)

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once()


@pytest.mark.parametrize(
    "value",
    ["NaN", "Infinity", "-Infinity"]
)
def test_non_finite_decimal(cereal_editor, qtbot, value):
    cereal_editor.name.setText("Test cereal")
    cereal_editor.fields["fiber"].setText(value)

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once_with(
        cereal_editor,
        "Invalid input",
        "Fiber must be finite."
    )


def test_reports_all_invalid_fields_before_saving(cereal_editor, qtbot):
    cereal_editor.name.setText("x" * 151)
    cereal_editor.fields["calories"].setText("-1")
    cereal_editor.fields["shelf"].setText("4")
    cereal_editor.fields["cups"].setText("0")
    cereal_editor.fields["fiber"].setText("abc")
    cereal_editor.show()

    with patch(
        "frontend.Widgets.cereal_editor.QMessageBox.warning"
    ) as warning:
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    warning.assert_called_once_with(
        cereal_editor,
        "Invalid input",
        "Name must be at most 150 characters.\n"
        "Calories must be zero or greater.\n"
        "Shelf must be between 1 and 3.\n"
        "Fiber must be a number.\n"
        "Cups must be greater than zero."
    )
    assert cereal_editor.focusWidget() is cereal_editor.name
    assert not cereal_editor.loading
    assert cereal_editor.name.property("invalid")
    assert cereal_editor.fields["calories"].property("invalid")
    assert cereal_editor.fields["shelf"].property("invalid")
    assert cereal_editor.fields["fiber"].property("invalid")
    assert cereal_editor.fields["cups"].property("invalid")
    assert not cereal_editor.fields["protein"].property("invalid")

    cereal_editor.name.setText("x" * 150)
    with patch("frontend.Widgets.cereal_editor.QMessageBox.warning"):
        with qtbot.assertNotEmitted(cereal_editor.save_requested):
            cereal_editor.validate_input()

    assert not cereal_editor.name.property("invalid")
    assert cereal_editor.fields["calories"].property("invalid")
    assert cereal_editor.focusWidget() is cereal_editor.fields["calories"]

    cereal_editor.fields["calories"].setText("0")
    cereal_editor.fields["shelf"].setText("3")
    cereal_editor.fields["cups"].setText("0.01")
    cereal_editor.fields["fiber"].setText("0")

    with qtbot.waitSignal(cereal_editor.save_requested, timeout=1000) as signal:
        cereal_editor.validate_input()

    assert signal.args[0]["calories"] == 0
    assert signal.args[0]["shelf"] == 3
    assert signal.args[0]["cups"] == "0.01"
    assert signal.args[0]["carbohydrates"] is None
    assert not any(
        widget.property("invalid") for widget in cereal_editor.fields.values()
    )


def test_server_save_errors_preserve_input_and_highlight_fields(cereal_editor, qtbot):
    cereal_editor.name.setText("Entered name")
    cereal_editor.fields["fiber"].setText("1.234")
    cereal_editor.show()

    cereal_editor.show_save_errors([
        ("fiber", "Use at most two decimal places."),
        ("", "Please check your input.")
    ])

    assert cereal_editor.save_error.isVisible()
    assert cereal_editor.save_error.text() == (
        "Fiber: Use at most two decimal places.\nPlease check your input."
    )
    assert cereal_editor.fields["fiber"].property("invalid")
    assert not cereal_editor.name.property("invalid")
    assert cereal_editor.focusWidget() is cereal_editor.fields["fiber"]
    assert cereal_editor.name.text() == "Entered name"
    assert cereal_editor.fields["fiber"].text() == "1.234"

    cereal_editor.fields["fiber"].setText("1.23")
    with qtbot.waitSignal(cereal_editor.save_requested, timeout=1000):
        cereal_editor.validate_input()

    assert cereal_editor.save_error.isHidden()
    assert not cereal_editor.fields["fiber"].property("invalid")


def test_cancel(cereal_editor, qtbot):
    cancel_button = cereal_editor.buttons.button(
        QDialogButtonBox.StandardButton.Cancel
    )

    with qtbot.waitSignal(
        cereal_editor.rejected,
        timeout=1000
    ):
        qtbot.mouseClick(
            cancel_button,
            Qt.MouseButton.LeftButton
        )

    assert cereal_editor.result() == QDialog.DialogCode.Rejected


def test_loading_disables_controls(cereal_editor):
    cereal_editor.set_loading(True)

    assert cereal_editor.loading
    assert not cereal_editor.name.isEnabled()
    assert not cereal_editor.manufacturer.isEnabled()
    assert not cereal_editor.cereal_type.isEnabled()
    assert not cereal_editor.buttons.isEnabled()

    for widget in cereal_editor.fields.values():
        assert not widget.isEnabled()

    save_button = cereal_editor.buttons.button(
        QDialogButtonBox.StandardButton.Save
    )

    assert save_button.text() == "Saving..."


def test_loading_finished_restores_controls(cereal_editor):
    cereal_editor.set_loading(True)
    cereal_editor.set_loading(False)

    assert not cereal_editor.loading
    assert cereal_editor.name.isEnabled()
    assert cereal_editor.manufacturer.isEnabled()
    assert cereal_editor.cereal_type.isEnabled()
    assert cereal_editor.buttons.isEnabled()

    for widget in cereal_editor.fields.values():
        assert widget.isEnabled()

    save_button = cereal_editor.buttons.button(
        QDialogButtonBox.StandardButton.Save
    )

    assert save_button.text() == "Save"


def test_reject_while_loading(cereal_editor, qtbot):
    cereal_editor.show()
    cereal_editor.set_loading(True)

    try:
        with qtbot.assertNotEmitted(cereal_editor.rejected):
            cereal_editor.reject()

        assert cereal_editor.isVisible()
    finally:
        cereal_editor.set_loading(False)


def test_duplicate_save_request(cereal_editor, cereal, qtbot):
    cereal_editor.set_cereal(cereal)
    cereal_editor.set_loading(True)

    with qtbot.assertNotEmitted(cereal_editor.save_requested):
        cereal_editor.validate_input()
