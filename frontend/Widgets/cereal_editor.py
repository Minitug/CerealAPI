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
            value = widget.text().strip()

            if not value and field in self.NULLABLE_FIELDS:
                data[field] = None
            elif field in self.INTEGER_FIELDS:
                data[field] = int(value)
            else:
                data[field] = value

        return data


    def validate_input(self) -> None:

        if self.loading:
            return
        
        try:
            data = self.get_data()

            if not data["name"]:
                raise ValueError("Name is required.")

            if data["manufacturer_id"] is None:
                raise ValueError("Select a manufacturer.")

            if data["cereal_type_id"] is None:
                raise ValueError("Select a cereal type.")

            for field in self.DECIMAL_FIELDS:
                value = data[field]

                if value is not None:
                    if not Decimal(value).is_finite():
                        raise ValueError(
                            f"{self.DECIMAL_FIELDS[field]} must be finite."
                        )

        except (ValueError, InvalidOperation) as error:
            QMessageBox.warning(
                self,
                "Invalid input",
                str(error) or "Enter valid numeric values."
            )
            return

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