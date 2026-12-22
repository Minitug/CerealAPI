from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QComboBox,
    QPushButton,
    QGroupBox,
    QMessageBox
)

from frontend.Widgets.filter_row import FilterRow


class FilterPanel(QWidget):
    filters_applied = Signal(dict)

    def __init__(self):
        super().__init__()

        self.filter_rows: list[FilterRow] = []

        self.manufacturer = QComboBox()
        self.manufacturer.addItem("All manufacturers", None)

        self.cereal_type = QComboBox()
        self.cereal_type.addItem("All types", None)

        self.sort_field = QComboBox()
        self.sort_field.addItem("ID", "cereal_id")
        self.sort_field.addItem("Manufacturer", "manufacturer_name")
        self.sort_field.addItem("Type", "cereal_type_name")

        for key, name in FilterRow.FIELDS.items():
            self.sort_field.addItem(name, key)

        self.sort_order = QComboBox()
        self.sort_order.addItem("Ascending", "asc")
        self.sort_order.addItem("Descending", "desc")

        basic_layout = QFormLayout()
        basic_layout.addRow("Manufacturer", self.manufacturer)
        basic_layout.addRow("Cereal type", self.cereal_type)

        sorting_layout = QFormLayout()
        sorting_layout.addRow("Sort by", self.sort_field)
        sorting_layout.addRow("Order", self.sort_order)

        top_layout = QHBoxLayout()
        top_layout.addLayout(basic_layout, 1)
        top_layout.addLayout(sorting_layout, 1)

        self.advanced_layout = QVBoxLayout()

        self.add_button = QPushButton("Add filter")
        self.apply_button = QPushButton("Apply filters")
        self.reset_button = QPushButton("Reset filters")

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.add_button)
        button_layout.addStretch()
        button_layout.addWidget(self.reset_button)
        button_layout.addWidget(self.apply_button)

        group_layout = QVBoxLayout()
        group_layout.addLayout(top_layout)
        group_layout.addLayout(self.advanced_layout)
        group_layout.addLayout(button_layout)

        group = QGroupBox("Filters and sorting")
        group.setLayout(group_layout)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(group)

        self.add_button.clicked.connect(self.add_filter)
        self.apply_button.clicked.connect(self.apply_filters)
        self.reset_button.clicked.connect(self.reset_filters)

    def set_manufacturers(self, manufacturers: list[dict]) -> None:
        self.manufacturer.clear()
        self.manufacturer.addItem("All manufacturers", None)

        for manufacturer in manufacturers:
            self.manufacturer.addItem(
                manufacturer["name"],
                manufacturer["manufacturer_id"]
            )

    def set_cereal_types(self, cereal_types: list[dict]) -> None:
        self.cereal_type.clear()
        self.cereal_type.addItem("All types", None)

        for cereal_type in cereal_types:
            self.cereal_type.addItem(
                cereal_type["name"],
                cereal_type["cereal_type_id"]
            )

    def add_filter(self) -> None:
        row = FilterRow()
        row.remove_requested.connect(self.remove_filter)

        self.filter_rows.append(row)
        self.advanced_layout.addWidget(row)

    def remove_filter(self, row: FilterRow) -> None:
        self.filter_rows.remove(row)
        self.advanced_layout.removeWidget(row)
        row.deleteLater()

    def get_params(self) -> dict:
        params = {
            "sort": self.sort_field.currentData(),
            "order": self.sort_order.currentData()
        }

        manufacturer_id = self.manufacturer.currentData()
        cereal_type_id = self.cereal_type.currentData()

        if manufacturer_id is not None:
            params["manufacturer_id"] = manufacturer_id

        if cereal_type_id is not None:
            params["cereal_type_id"] = cereal_type_id

        for row in self.filter_rows:
            result = row.get_filter()

            if result is None:
                continue

            key, value = result

            if key in params:
                raise ValueError(f"Duplicate filter: {key}")

            params[key] = value

        return params

    def apply_filters(self) -> None:
        try:
            params = self.get_params()
        except ValueError as error:
            QMessageBox.warning(
                self,
                "Invalid filters",
                str(error)
            )
            return

        self.filters_applied.emit(params)

    def reset_filters(self) -> None:
        self.manufacturer.setCurrentIndex(0)
        self.cereal_type.setCurrentIndex(0)
        self.sort_field.setCurrentIndex(0)
        self.sort_order.setCurrentIndex(0)

        for row in self.filter_rows.copy():
            self.remove_filter(row)

        self.apply_filters()
