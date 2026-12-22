from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QComboBox,
    QLineEdit,
    QPushButton
)


class FilterRow(QWidget):
    remove_requested = Signal(object)

    FIELDS = {
        "name": "Name",
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sodium": "Sodium",
        "fiber": "Fiber",
        "carbohydrates": "Carbohydrates",
        "sugars": "Sugars",
        "potassium": "Potassium",
        "vitamins": "Vitamins",
        "shelf": "Shelf",
        "weight": "Weight",
        "cups": "Cups",
        "rating": "Rating"
    }

    OPERATORS = {
        "eq": "=",
        "ne": "!=",
        "gt": ">",
        "gte": ">=",
        "lt": "<",
        "lte": "<="
    }

    def __init__(self):
        super().__init__()

        self.field = QComboBox()

        for key, name in self.FIELDS.items():
            self.field.addItem(name, key)

        self.operator = QComboBox()

        self.value = QLineEdit()
        self.value.setPlaceholderText("Value")

        self.remove_button = QPushButton("Remove")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.field, 2)
        layout.addWidget(self.operator, 1)
        layout.addWidget(self.value, 2)
        layout.addWidget(self.remove_button)

        self.field.currentIndexChanged.connect(
            self.update_operators
        )

        self.remove_button.clicked.connect(
            lambda: self.remove_requested.emit(self)
        )

        self.update_operators()

    def update_operators(self) -> None:
        self.operator.clear()

        field = self.field.currentData()

        for key, name in self.OPERATORS.items():
            if field == "name" and key not in ("eq", "ne"):
                continue

            self.operator.addItem(name, key)

    def get_filter(self) -> tuple[str, str] | None:
        value = self.value.text().strip()

        if not value:
            return None

        field = self.field.currentData()
        operator = self.operator.currentData()

        return f"{field}_{operator}", value
