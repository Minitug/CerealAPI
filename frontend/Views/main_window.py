import httpx

from frontend.Widgets.cereal_editor import CerealEditor
from frontend.Widgets.login_dialog import LoginDialog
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
    QSplitter,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QDialog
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

        self.manufacturers: list[dict] = []
        self.cereal_types: list[dict] = []
        self.current_params: dict | None = None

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

        self.current_user: dict | None = None

        self.auth_label = QLabel("Not logged in")
        self.login_button = QPushButton("Login")
        self.logout_button = QPushButton("Logout")

        self.create_button = QPushButton("Create cereal")
        self.edit_button = QPushButton("Edit cereal")
        self.delete_button = QPushButton("Delete cereal")

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.create_button)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.delete_button)
        toolbar.addStretch()
        toolbar.addWidget(self.auth_label)
        toolbar.addWidget(self.login_button)
        toolbar.addWidget(self.logout_button)

        layout = QVBoxLayout()
        layout.addLayout(toolbar)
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


        self.login_button.clicked.connect(self.on_login)
        self.logout_button.clicked.connect(self.on_logout)

        self.create_button.clicked.connect(self.on_create)
        self.edit_button.clicked.connect(self.on_edit)
        self.delete_button.clicked.connect(self.on_delete)

        self.table.itemSelectionChanged.connect(
            self.update_action_states
        )

        self.update_action_states()

        self.load_lookups()
        self.load_cereals()

    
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
            self.manufacturers = self.api.get_manufacturers()
            self.cereal_types = self.api.get_cereal_types()

            self.filter_panel.set_manufacturers(
                self.manufacturers
            )

            self.filter_panel.set_cereal_types(
                self.cereal_types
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

        self.current_params = params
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

    def on_login(self) -> None:
        dialog = LoginDialog(self)

        while dialog.exec() == QDialog.DialogCode.Accepted:
            username, password = dialog.get_credentials()

            try:
                self.current_user = self.api.login(
                    username, password
                )
            except httpx.HTTPStatusError as error:
                if error.response.status_code == 401:
                    dialog.show_error(
                        "Invalid username or password."
                    )
                else:
                    dialog.show_error(str(error))

                continue
            except httpx.HTTPError as error:
                dialog.show_error(str(error))
                continue

            dialog.password.clear()
            self.update_action_states()
            self.statusBar().showMessage("Login successful.")
            break


    def on_logout(self) -> None:
        self.api.logout()
        self.current_user = None

        self.update_action_states()
        self.statusBar().showMessage("Logged out.")


    def update_action_states(self) -> None:
        authenticated = self.api.is_authenticated
        selected = bool(self.table.selectedItems())

        self.login_button.setVisible(not authenticated)
        self.logout_button.setVisible(authenticated)

        self.create_button.setEnabled(authenticated)
        self.edit_button.setEnabled(authenticated and selected)
        self.delete_button.setEnabled(authenticated and selected)

        if self.current_user is not None:
            username = self.current_user["username"]
            self.auth_label.setText(f"Logged in as {username}")
        else:
            self.auth_label.setText("Not logged in")


    def get_selected_cereal_id(self) -> int | None:
        selected = self.table.selectedItems()

        if not selected:
            return None

        row = selected[0].row()

        return int(self.table.item(row, 0).text())


    def on_create(self) -> None:
        dialog = CerealEditor(
            self.manufacturers,
            self.cereal_types,
            parent=self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                cereal = self.api.create_cereal(
                    dialog.get_data()
                )
            except httpx.HTTPError as error:
                self.show_api_error(error)
                continue

            self.load_cereals(self.current_params)

            self.statusBar().showMessage(
                f"Created {cereal['name']}."
            )
            break


    def on_edit(self) -> None:
        cereal_id = self.get_selected_cereal_id()

        if cereal_id is None:
            return

        try:
            cereal = self.api.get_cereal(cereal_id)
        except httpx.HTTPError as error:
            self.show_api_error(error)
            return

        dialog = CerealEditor(
            self.manufacturers,
            self.cereal_types,
            cereal=cereal,
            parent=self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                updated = self.api.update_cereal(
                    cereal_id,
                    dialog.get_data()
                )
            except httpx.HTTPError as error:
                self.show_api_error(error)
                continue

            self.load_cereals(self.current_params)

            self.statusBar().showMessage(
                f"Updated {updated['name']}."
            )
            break


    def on_delete(self) -> None:
        cereal_id = self.get_selected_cereal_id()

        if cereal_id is None:
            return

        row = self.table.selectedItems()[0].row()
        name = self.table.item(row, 1).text()

        answer = QMessageBox.question(
            self,
            "Delete cereal",
            f"Are you sure you want to delete '{name}'?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.api.delete_cereal(cereal_id)
        except httpx.HTTPError as error:
            self.show_api_error(error)
            return

        self.load_cereals(self.current_params)

        self.statusBar().showMessage(
            f"Deleted {name}."
        )


    def show_api_error(self, error: httpx.HTTPError) -> None:
        message = str(error)

        if isinstance(error, httpx.HTTPStatusError):
            try:
                detail = error.response.json().get("detail")

                if isinstance(detail, str):
                    message = detail

                elif isinstance(detail, list):
                    messages = []

                    for item in detail:
                        field = ".".join(
                            str(part)
                            for part in item.get("loc", [])
                            if part != "body"
                        )

                        messages.append(
                            f"{field}: {item.get('msg', 'Invalid value')}"
                        )

                    message = "\n".join(messages)

            except (ValueError, AttributeError):
                pass

        QMessageBox.warning(
            self,
            "API Error",
            message
        )