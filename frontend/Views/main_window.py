import httpx

from frontend.Widgets.cereal_editor import CerealEditor
from frontend.Widgets.login_dialog import LoginDialog
from PySide6.QtCore import Qt, QThreadPool, Slot
from frontend.Workers.worker import Worker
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

        self.thread_pool = QThreadPool(self)
        self.loading_cereals = False
        self.pending_params = None
        self.details_request_id = 0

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
        self.details_request_id += 1
        request_id = self.details_request_id

        cereal_id = self.get_selected_cereal_id()

        self.details.clear()

        if cereal_id is None:
            return

        self.statusBar().showMessage("Loading cereal details...")

        self.run_worker(
            self.fetch_cereal_details,
            self.on_cereal_details_loaded,
            self.on_loading_error,
            cereal_id,
            request_id
        )


    def fetch_cereal_details(
        self,
        cereal_id: int,
        request_id: int
    ) -> tuple:
        try:
            cereal = self.api.get_cereal(cereal_id)
        except httpx.HTTPError as error:
            return request_id, None, None, error

        return request_id, cereal, cereal_id, None


    @Slot(object)
    def on_cereal_details_loaded(self, result) -> None:
        request_id, cereal, cereal_id, error = result

        if request_id != self.details_request_id:
            return

        if error is not None:
            self.statusBar().showMessage(str(error))
            return

        self.details.set_cereal(cereal)

        self.run_worker(
            self.fetch_cereal_image,
            self.on_cereal_image_loaded,
            self.on_loading_error,
            cereal_id,
            request_id
        )


    def fetch_cereal_image(
        self,
        cereal_id: int,
        request_id: int
    ) -> tuple:
        try:
            image = self.api.get_image(cereal_id)
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 404:
                return request_id, None, None

            return request_id, None, error
        except httpx.HTTPError as error:
            return request_id, None, error

        return request_id, image, None


    @Slot(object)
    def on_cereal_image_loaded(self, result) -> None:
        request_id, image, error = result

        if request_id != self.details_request_id:
            return

        self.details.set_image(image)

        if error is not None:
            self.statusBar().showMessage(str(error))
        else:
            self.statusBar().showMessage("Cereal details loaded.")


    def run_worker(
        self,
        function,
        on_result,
        on_error,
        *args,
        on_finished=None,
        **kwargs
    ) -> None:
        worker = Worker(function, *args, **kwargs)

        worker.signals.result.connect(
            on_result,
            Qt.ConnectionType.QueuedConnection
        )

        worker.signals.error.connect(
            on_error,
            Qt.ConnectionType.QueuedConnection
        )

        if on_finished is not None:
            worker.signals.finished.connect(
                on_finished,
                Qt.ConnectionType.QueuedConnection
            )

        self.thread_pool.start(worker)


    def load_lookups(self) -> None:
        self.run_worker(
            self.fetch_lookups,
            self.on_lookups_loaded,
            self.on_loading_error
        )


    def fetch_lookups(self) -> tuple[list[dict], list[dict]]:
        return (
            self.api.get_manufacturers(),
            self.api.get_cereal_types()
        )


    @Slot(object)
    def on_lookups_loaded(self, result) -> None:
        self.manufacturers, self.cereal_types = result

        self.filter_panel.set_manufacturers(
            self.manufacturers
        )

        self.filter_panel.set_cereal_types(
            self.cereal_types
        )
            

    def load_cereals(self, params: dict | None = None) -> None:
        if self.loading_cereals:
            return

        self.loading_cereals = True
        self.pending_params = params

        self.filter_panel.setEnabled(False)
        self.table.setEnabled(False)
        self.statusBar().showMessage("Loading cereals...")

        self.run_worker(
            self.api.get_cereals,
            self.on_cereals_loaded,
            self.on_loading_error,
            params,
            on_finished=self.on_cereals_loading_finished
        )


    @Slot(object)
    def on_cereals_loaded(self, cereals: list[dict]) -> None:
        self.current_params = self.pending_params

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


    @Slot()
    def on_cereals_loading_finished(self) -> None:
        self.loading_cereals = False
        self.pending_params = None
        self.filter_panel.setEnabled(True)
        self.table.setEnabled(True)


    @Slot(object)
    def on_loading_error(self, error: Exception) -> None:
        self.statusBar().showMessage("Loading failed.")

        QMessageBox.critical(
            self,
            "API Error",
            str(error)
        )

    def on_login(self) -> None:
        self.login_dialog = LoginDialog(self)

        self.login_dialog.login_requested.connect(
            self.authenticate
        )

        self.login_dialog.exec()
        self.login_dialog.deleteLater()
        self.login_dialog = None


    @Slot(str, str)
    def authenticate(self, username: str, password: str) -> None:
        self.run_worker(
            self.api.login,
            self.on_login_success,
            self.on_login_error,
            username,
            password
        )


    @Slot(object)
    def on_login_success(self, user: dict) -> None:
        self.current_user = user

        self.login_dialog.password.clear()
        self.login_dialog.set_loading(False)
        self.login_dialog.accept()

        self.update_action_states()
        self.statusBar().showMessage("Login successful.")


    @Slot(object)
    def on_login_error(self, error: Exception) -> None:
        self.login_dialog.set_loading(False)

        if (
            isinstance(error, httpx.HTTPStatusError)
            and error.response.status_code == 401
        ):
            self.login_dialog.show_error(
                "Invalid username or password."
            )
        else:
            self.login_dialog.show_error(str(error))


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


    def closeEvent(self, event) -> None:
        self.thread_pool.waitForDone()
        super().closeEvent(event)