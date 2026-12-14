import httpx


from PySide6.QtCore import Qt
from frontend.Widgets.cereal_details import CerealDetails
from frontend.Widgets.filter_panel import FilterPanel
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
    QSplitter
)

from frontend.Services.api_client import ApiClient


class MainWindow(QMainWindow):
    COLUMNS = {
        "cereal_id": "ID",
        "name": "Name",
        "manufacturer_name": "Manufacturer",
        "cereal_type_name": "Type",
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sugars": "Sugars",
        "rating": "Rating"
    }

    def __init__(self, api: ApiClient):
        super().__init__()

        self.api = api

        self.setWindowTitle("Cereal API")
        self.resize(1200, 700)

        self.table = QTableWidget()
        self.table.setColumnCount(len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(
            list(self.COLUMNS.values())
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )

        self.details = CerealDetails()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.table)
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([900, 300])

        self.filter_panel = FilterPanel()

        layout = QVBoxLayout()
        layout.addWidget(self.filter_panel)
        layout.addWidget(splitter, 1)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.table.itemSelectionChanged.connect(
            self.on_cereal_selected
        )

        self.filter_panel.filters_applied.connect(
            self.load_cereals
        )

        self.load_lookups()
        self.load_cereals()

    def load_cereals(self) -> None:
        try:
            cereals = self.api.get_cereals()
        except httpx.HTTPError as error:
            QMessageBox.critical(
                self,
                "API Error",
                str(error)
            )
            return

        self.table.setRowCount(len(cereals))

        for row, cereal in enumerate(cereals):
            for column, field in enumerate(self.COLUMNS):
                value = cereal[field]
                item = QTableWidgetItem(
                    "" if value is None else str(value)
                )
                self.table.setItem(row, column, item)

        self.statusBar().showMessage(
            f"{len(cereals)} cereals loaded."
        )

    def on_cereal_selected(self) -> None:
        selected = self.table.selectedItems()

        if not selected:
            self.details.clear()
            return

        row = selected[0].row()
        cereal_id = int(self.table.item(row, 0).text())

        self.details.clear()

        try:
            cereal = self.api.get_cereal(cereal_id)
            self.details.set_cereal(cereal)
        except httpx.HTTPError as error:
            self.statusBar().showMessage(str(error))
            return

        try:
            image = self.api.get_image(cereal_id)
            self.details.set_image(image)
        except httpx.HTTPStatusError as error:
            if error.response.status_code != 404:
                self.statusBar().showMessage(str(error))

            self.details.set_image(None)
        except httpx.HTTPError as error:
            self.details.set_image(None)
            self.statusBar().showMessage(str(error))


    def load_lookups(self) -> None:
        try:
            self.filter_panel.set_manufacturers(
                self.api.get_manufacturers()
            )

            self.filter_panel.set_cereal_types(
                self.api.get_cereal_types()
            )
        except httpx.HTTPError as error:
            QMessageBox.critical(
                self,
                "API Error",
                str(error)
            )

    def load_cereals(self, params: dict | None = None) -> None:
        try:
            cereals = self.api.get_cereals(params)
        except httpx.HTTPError as error:
            QMessageBox.critical(
                self,
                "API Error",
                str(error)
            )
            return

        self.table.clearSelection()
        self.details.clear()

        self.table.setRowCount(len(cereals))

        for row, cereal in enumerate(cereals):
            for column, field in enumerate(self.COLUMNS):
                value = cereal[field]
                item = QTableWidgetItem(
                    "" if value is None else str(value)
                )
                self.table.setItem(row, column, item)

        self.statusBar().showMessage(
            f"{len(cereals)} cereals loaded."
        )