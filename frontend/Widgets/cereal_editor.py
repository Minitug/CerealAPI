from decimal import Decimal, InvalidOperation
from PySide6.QtCore import Signal

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QDialogButtonBox,
    QMessageBox
)


class CerealEditor(QDialog):

    save_requested = Signal(dict)

    INTEGER_FIELDS = {
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sodium": "Sodium",
        "sugars": "Sugars",
        "potassium": "Potassium",
        "vitamins": "Vitamins",
        "shelf": "Shelf"
    }

    DECIMAL_FIELDS = {
        "fiber": "Fiber",
        "carbohydrates": "Carbohydrates",
        "weight": "Weight",
        "cups": "Cups",
        "rating": "Rating"
    }

    NULLABLE_FIELDS = {
        "carbohydrates",
        "sugars",
        "potassium"
    }

    DEFAULT_VALUES = {
        "shelf": "1",
        "weight": "1.00",
        "cups": "1.00"
    }

    def __init__(
        self,
        manufacturers: list[dict],
        cereal_types: list[dict],
        cereal: dict | None = None,
        parent=None
    ):
        super().__init__(parent)

        self.loading = False

        self.setWindowTitle(
            "Create cereal" if cereal is None else "Edit cereal"
        )
        self.setMinimumWidth(400)

        self.name = QLineEdit()
        self.manufacturer = QComboBox()
        self.cereal_type = QComboBox()

        for manufacturer in manufacturers:
            self.manufacturer.addItem(
                manufacturer["name"],
                manufacturer["manufacturer_id"]
            )

        for cereal_type in cereal_types:
            self.cereal_type.addItem(
                cereal_type["name"],
                cereal_type["cereal_type_id"]
            )

        form = QFormLayout()
        form.addRow("Name", self.name)
        form.addRow("Manufacturer", self.manufacturer)
        form.addRow("Type", self.cereal_type)

        self.fields: dict[str, QLineEdit] = {}

        for field, label in {
            **self.INTEGER_FIELDS,
            **self.DECIMAL_FIELDS
        }.items():
            widget = QLineEdit()

            if field in self.NULLABLE_FIELDS:
                widget.setPlaceholderText("Optional")
            else:
                widget.setText(
                    self.DEFAULT_VALUES.get(field, "0")
                )

            self.fields[field] = widget
            form.addRow(label, widget)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.buttons)

        self.setStyleSheet(
            'QLineEdit[invalid="true"], QComboBox[invalid="true"] {'
            ' border: 2px solid #c62828; }'
        )

        self.buttons.accepted.connect(self.validate_input)
        self.buttons.rejected.connect(self.reject)

        if cereal is not None:
            self.set_cereal(cereal)

    def set_cereal(self, cereal: dict) -> None:
        self.name.setText(cereal["name"])

        self.manufacturer.setCurrentIndex(
            self.manufacturer.findData(
                cereal["manufacturer_id"]
            )
        )

        self.cereal_type.setCurrentIndex(
            self.cereal_type.findData(
                cereal["cereal_type_id"]
            )
        )

        for field, widget in self.fields.items():
            value = cereal.get(field)

            widget.setText(
                "" if value is None else str(value)
            )

    def get_data(self) -> dict:
        data = {
            "name": self.name.text().strip(),
            "manufacturer_id": self.manufacturer.currentData(),
            "cereal_type_id": self.cereal_type.currentData()
        }

        for field, widget in self.fields.items():
            data[field] = self.read_numeric_field(field, widget)

        return data


    def read_numeric_field(self, field: str, widget: QLineEdit):
        value = widget.text().strip()
        if not value and field in self.NULLABLE_FIELDS:
            return None

        if field in self.INTEGER_FIELDS:
            try:
                return int(value)
            except ValueError:
                raise ValueError(
                    f"{self.INTEGER_FIELDS[field]} must be a whole number."
                ) from None

        return value


    def validate_numeric_field(self, field: str, widget: QLineEdit) -> None:
        value = self.read_numeric_field(field, widget)
        if value is None:
            return

        label = self.INTEGER_FIELDS.get(field) or self.DECIMAL_FIELDS[field]
        try:
            number = Decimal(value)
        except InvalidOperation:
            raise ValueError(f"{label} must be a number.") from None

        if not number.is_finite():
            raise ValueError(f"{label} must be finite.")
        if field == "shelf" and not 1 <= number <= 3:
            raise ValueError("Shelf must be between 1 and 3.")
        if field in ("weight", "cups") and number <= 0:
            raise ValueError(f"{label} must be greater than zero.")
        if number < 0:
            raise ValueError(f"{label} must be zero or greater.")


    def validate_input(self) -> None:
        if self.loading:
            return

        errors = []
        name = self.name.text().strip()
        if not name:
            errors.append((self.name, "Name is required."))
        elif len(name) > 150:
            errors.append((self.name, "Name must be at most 150 characters."))

        if self.manufacturer.currentData() is None:
            errors.append((self.manufacturer, "Select a manufacturer."))
        if self.cereal_type.currentData() is None:
            errors.append((self.cereal_type, "Select a cereal type."))

        for field, widget in self.fields.items():
            try:
                self.validate_numeric_field(field, widget)
            except ValueError as error:
                errors.append((widget, str(error)))

        invalid_widgets = {widget for widget, _ in errors}
        for widget in (self.name, self.manufacturer, self.cereal_type, *self.fields.values()):
            invalid = widget in invalid_widgets
            if bool(widget.property("invalid")) != invalid:
                widget.setProperty("invalid", invalid)
                widget.style().unpolish(widget)
                widget.style().polish(widget)
                widget.update()

        if errors:
            QMessageBox.warning(
                self,
                "Invalid input",
                "\n".join(message for _, message in errors)
            )
            errors[0][0].setFocus()
            return

        data = self.get_data()
        self.set_loading(True)
        self.save_requested.emit(data)


    def set_loading(self, loading: bool) -> None:
        self.loading = loading

        self.name.setEnabled(not loading)
        self.manufacturer.setEnabled(not loading)
        self.cereal_type.setEnabled(not loading)

        for widget in self.fields.values():
            widget.setEnabled(not loading)

        self.buttons.setEnabled(not loading)

        self.buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText(
            "Saving..." if loading else "Save"
        )


    def reject(self) -> None:
        if not self.loading:
            super().reject()
