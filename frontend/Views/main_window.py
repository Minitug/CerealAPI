import httpx
import time
from decimal import Decimal

from frontend.Widgets.cereal_editor import CerealEditor
from frontend.Widgets.login_dialog import LoginDialog
from PySide6.QtCore import QEvent, Qt, QThreadPool, QTimer, Slot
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
        "name": "Name",
        "manufacturer_name": "Manufacturer",
        "cereal_type_name": "Type",
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sugars": "Sugars",
        "rating": "Rating"
    }
    NUMERIC_COLUMNS = {"calories", "protein", "fat", "sugars", "rating"}

    def __init__(self, api: ApiClient):
        super().__init__()

        self.api = api

        self.thread_pool = QThreadPool(self)

        self.closing = False

        self.shutdown_timer = QTimer(self)
        self.shutdown_timer.setInterval(100)
        self.shutdown_timer.timeout.connect(self.check_shutdown)

        self.checking_backend = False
        self.health_timer = QTimer(self)
        self.health_timer.setSingleShot(True)
        self.health_timer.setInterval(2000)
        self.health_timer.timeout.connect(self.check_backend)


        self.loading_lookups = False
        self.lookup_error: str | None = None
        self.loading_cereals = False
        self.failed_cereal_load: tuple[dict | None, str | None] | None = None
        self.pending_params = None
        self.pending_status_message: str | None = None
        self.details_request_id = 0

        self.editing_cereal = False
        self.logging_out = False
        self.editing_cereal_id: int | None = None

        self.deleting_cereal = False
        self.deleting_cereal_name: str | None = None

        self.manufacturers: list[dict] = []
        self.cereal_types: list[dict] = []
        self.current_params: dict | None = None

        self.setWindowTitle("Cereal API")
        self.resize(1200, 700)

        self.table = QTableWidget()
        self.columns_fitted = False
        self.fitting_columns = False
        self.fitted_name_width: int | None = None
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
            QHeaderView.ResizeMode.Interactive
        )
        self.table.horizontalHeader().sectionResized.connect(self.on_column_resized)
        self.table.viewport().installEventFilter(self)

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
        self.auto_fit_button = QPushButton("Auto-fit columns")
        self.auto_fit_button.clicked.connect(self.auto_fit_columns)

        self.retry_loading_button = QPushButton("Retry loading")
        self.retry_loading_button.clicked.connect(self.retry_loading)
        self.backend_status = QLabel()
        self.statusBar().addPermanentWidget(self.backend_status)
        self.backend_status.hide()
        self.statusBar().addPermanentWidget(self.retry_loading_button)
        self.retry_loading_button.hide()

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.create_button)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.delete_button)
        toolbar.addWidget(self.auto_fit_button)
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
        if self.loading_cereals or self.closing:
            return
        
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
        except Exception as error:
            return request_id, None, None, error

        return request_id, cereal, cereal_id, None


    @Slot(object)
    def on_cereal_details_loaded(self, result) -> None:
        request_id, cereal, cereal_id, error = result

        if request_id != self.details_request_id:
            return

        if error is not None:
            self.note_connection_error(error)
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
        except Exception as error:
            return request_id, None, error

        return request_id, image, None


    @Slot(object)
    def on_cereal_image_loaded(self, result) -> None:
        request_id, image, error = result

        if request_id != self.details_request_id:
            return

        self.details.set_image(image)

        if error is not None:
            self.note_connection_error(error)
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
        if self.closing:
            return
        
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


    def set_backend_status(self, message: str, colour: str) -> None:
        self.backend_status.setText(
            f'<span style="color: {colour}">●</span> {message}'
        )
        self.backend_status.setAccessibleName(message)
        self.backend_status.show()


    def has_failed_load(self) -> bool:
        return self.lookup_error is not None or self.failed_cereal_load is not None


    def check_backend(self) -> None:
        if self.closing or self.checking_backend or not self.has_failed_load():
            return

        self.health_timer.stop()
        self.checking_backend = True
        self.run_worker(
            self.api.check_health,
            self.on_backend_reachable,
            self.on_backend_unavailable
        )


    @Slot(object)
    def on_backend_reachable(self, result) -> None:
        self.checking_backend = False
        if not self.closing and self.has_failed_load():
            self.set_backend_status("Backend reachable", "#22863a")


    @Slot(object)
    def on_backend_unavailable(self, error: Exception) -> None:
        self.checking_backend = False
        self.mark_backend_unavailable()


    def mark_backend_unavailable(self) -> None:
        if self.closing or not self.has_failed_load():
            return

        self.set_backend_status("Backend unavailable", "#c62828")
        if not self.checking_backend and not self.health_timer.isActive():
            self.health_timer.start()


    def note_connection_error(self, error: Exception) -> None:
        if isinstance(error, (httpx.NetworkError, httpx.TimeoutException)):
            self.mark_backend_unavailable()


    def retry_loading(self) -> None:
        if self.closing or self.loading_lookups or self.loading_cereals:
            return

        if self.lookup_error is not None:
            self.load_lookups()
        if self.failed_cereal_load is not None:
            params, success_message = self.failed_cereal_load
            self.load_cereals(params, success_message)


    def load_lookups(self) -> None:
        if self.loading_lookups or self.closing:
            return

        self.loading_lookups = True
        self.update_action_states()
        self.run_worker(
            self.fetch_lookups,
            self.on_lookups_loaded,
            self.on_lookups_error
        )


    def fetch_lookups(self) -> tuple[list[dict], list[dict]]:
        return (
            self.api.get_manufacturers(),
            self.api.get_cereal_types()
        )


    @Slot(object)
    def on_lookups_loaded(self, result) -> None:
        if self.closing:
            return
        
        self.manufacturers, self.cereal_types = result

        self.filter_panel.set_manufacturers(
            self.manufacturers
        )

        self.filter_panel.set_cereal_types(
            self.cereal_types
        )

        self.loading_lookups = False
        self.lookup_error = None
        self.update_action_states()


    @Slot(object)
    def on_lookups_error(self, error: Exception) -> None:
        if self.closing:
            return

        self.loading_lookups = False
        self.lookup_error = f"Could not load manufacturers and cereal types: {error}"
        self.note_connection_error(error)
        self.statusBar().showMessage(self.lookup_error)
        self.update_action_states()
            

    def load_cereals(
        self,
        params: dict | None = None,
        success_message: str | None = None
    ) -> None:
        if self.loading_cereals or self.closing:
            return

        self.loading_cereals = True
        self.details_request_id += 1
        self.pending_params = params
        self.pending_status_message = success_message

        self.update_action_states()
        self.statusBar().showMessage("Loading cereals...")

        self.run_worker(
            self.api.get_cereals,
            self.on_cereals_loaded,
            self.on_cereals_load_error,
            params,
            on_finished=self.on_cereals_loading_finished
        )


    @Slot(object)
    def on_cereals_loaded(self, cereals: list[dict]) -> None:
        if self.closing:
            return

        self.current_params = self.pending_params
        self.failed_cereal_load = None
        
        self.details_request_id += 1

        self.table.clearSelection()
        self.details.clear()

        self.table.setRowCount(len(cereals))

        for row, cereal in enumerate(cereals):
            for column, field in enumerate(self.COLUMNS):
                value = cereal[field]
                if field == "rating" and value is not None:
                    value = f"{Decimal(str(value)):.2f}"
                item = QTableWidgetItem(
                    "" if value is None else str(value)
                )
                if field in self.NUMERIC_COLUMNS:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if field == "name":
                    item.setData(Qt.ItemDataRole.UserRole, cereal["cereal_id"])
                self.table.setItem(row, column, item)

        if cereals and not self.columns_fitted:
            QTimer.singleShot(0, self.fit_columns_on_first_display)

        message = f"{len(cereals)} cereals loaded."

        if self.pending_status_message is not None:
            message = f"{self.pending_status_message} {message}"

        self.statusBar().showMessage(message)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self.columns_fitted:
            QTimer.singleShot(0, self.fit_columns_on_first_display)

    @Slot()
    def fit_columns_on_first_display(self) -> None:
        if self.closing or self.columns_fitted or not self.table.isVisible():
            return
        if not self.table.rowCount():
            return

        self.auto_fit_columns()
        self.columns_fitted = True

    @Slot()
    def auto_fit_columns(self) -> None:
        header = self.table.horizontalHeader()
        self.fitting_columns = True
        try:
            for column in range(self.table.columnCount()):
                content_width = self.table.sizeHintForColumn(column) + 8
                width = max(header.sectionSizeHint(column), content_width)
                self.table.setColumnWidth(column, width)
        finally:
            self.fitting_columns = False

        self.fitted_name_width = self.table.columnWidth(0)
        self.table.updateGeometries()
        self.fit_name_to_viewport()

    @Slot(int, int, int)
    def on_column_resized(self, column: int, old_size: int, new_size: int) -> None:
        if not self.fitting_columns:
            self.fitted_name_width = None

    def eventFilter(self, watched, event) -> bool:
        if watched is self.table.viewport() and event.type() == QEvent.Type.Resize:
            if self.fitted_name_width is not None:
                QTimer.singleShot(0, self.fit_name_to_viewport)
        return super().eventFilter(watched, event)

    @Slot()
    def fit_name_to_viewport(self) -> None:
        if self.closing or self.fitted_name_width is None:
            return

        header = self.table.horizontalHeader()
        other_width = header.length() - self.table.columnWidth(0)
        width = max(self.fitted_name_width, self.table.viewport().width() - other_width)
        self.fitting_columns = True
        try:
            self.table.setColumnWidth(0, width)
        finally:
            self.fitting_columns = False

    @Slot()
    def on_cereals_loading_finished(self) -> None:
        if self.closing:
            return

        self.loading_cereals = False
        self.pending_params = None
        self.pending_status_message = None
        self.update_action_states()


    @Slot(object)
    def on_cereals_load_error(self, error: Exception) -> None:
        if self.closing:
            return

        self.failed_cereal_load = self.pending_params, self.pending_status_message
        self.note_connection_error(error)
        message = "Could not refresh the cereal list."
        if self.pending_status_message is not None:
            message = f"{self.pending_status_message} {message}"

        self.statusBar().showMessage(message)
        self.update_action_states()
        QMessageBox.critical(self, "API Error", str(error))


    @Slot(object)
    def on_loading_error(self, error: Exception) -> None:
        if self.closing:
            return

        self.note_connection_error(error)
        self.statusBar().showMessage("Loading failed.")

        QMessageBox.critical(
            self,
            "API Error",
            str(error)
        )

    def on_login(self) -> None:
        self.show_login_dialog(self)


    def show_login_dialog(self, parent: QWidget, *, session_ended: bool = False) -> None:
        self.login_dialog = LoginDialog(parent)
        if session_ended:
            self.login_dialog.show_error("Your session has ended. Sign in again.")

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
        self.note_connection_error(error)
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
        if self.logging_out or self.closing:
            return

        self.logging_out = True
        self.update_action_states()
        self.run_worker(self.api.logout, self.on_logout_success, self.on_logout_error)


    @Slot(object)
    def on_logout_success(self, result) -> None:
        self.finish_logout("Logged out.")


    @Slot(object)
    def on_logout_error(self, error: Exception) -> None:
        self.finish_logout("Signed out locally. Could not confirm server logout.")


    def finish_logout(self, message: str) -> None:
        self.logging_out = False
        self.current_user = None

        self.update_action_states()
        if not self.closing:
            self.statusBar().showMessage(message)


    def update_action_states(self) -> None:
        has_failed_load = self.has_failed_load()
        self.retry_loading_button.setVisible(has_failed_load)
        if not has_failed_load:
            self.backend_status.hide()
            self.health_timer.stop()
        self.retry_loading_button.setEnabled(
            not self.closing and not self.loading_lookups and not self.loading_cereals
        )
        self.retry_loading_button.setToolTip(self.lookup_error or "")

        authenticated = self.api.is_authenticated
        self.details.set_id_visible(authenticated)
        selected = bool(self.table.selectedItems())

        busy = (
            self.editing_cereal
            or self.deleting_cereal
        )

        can_browse = not self.loading_cereals and not busy

        lookups_available = bool(
            self.manufacturers and self.cereal_types
        )

        can_modify = authenticated and can_browse and not self.logging_out

        self.filter_panel.setEnabled(
            can_browse and lookups_available
        )

        self.table.setEnabled(can_browse)

        self.login_button.setVisible(not authenticated)
        self.logout_button.setVisible(authenticated)

        self.login_button.setEnabled(not busy and not self.logging_out)
        self.logout_button.setEnabled(not busy and not self.logging_out)

        self.create_button.setVisible(authenticated)
        self.edit_button.setVisible(authenticated)
        self.delete_button.setVisible(authenticated)

        self.create_button.setEnabled(
            can_modify and lookups_available
        )
        self.edit_button.setEnabled(
            can_modify and selected and lookups_available
        )
        self.delete_button.setEnabled(
            can_modify and selected
        )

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

        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)


    def on_create(self) -> None:
        self.editor_dialog = CerealEditor(
            self.manufacturers,
            self.cereal_types,
            parent=self
        )

        self.editor_dialog.save_requested.connect(
            self.create_cereal
        )

        self.editor_dialog.exec()
        self.editor_dialog.deleteLater()
        self.editor_dialog = None


    @Slot(dict)
    def create_cereal(self, data: dict) -> None:
        self.run_worker(
            self.api.create_cereal,
            self.on_create_success,
            self.on_save_error,
            data
        )


    @Slot(object)
    def on_create_success(self, cereal: dict) -> None:
        self.editor_dialog.set_loading(False)
        self.editor_dialog.accept()

        self.load_cereals(
            self.current_params,
            success_message=f"Created {cereal['name']}."
        )


    @Slot(object)
    def on_save_error(self, error: Exception) -> None:
        self.editor_dialog.set_loading(False)
        if self.closing:
            return

        self.note_connection_error(error)
        if self.is_session_error(error):
            self.request_sign_in(self.editor_dialog)
            if self.api.is_authenticated:
                message = "Signed in again. Click Save to retry."
            else:
                message = "Your session has ended. Sign in again to save."
            self.editor_dialog.show_save_errors([("", message)])
            return

        self.editor_dialog.show_save_errors(self.get_api_errors(error))


    def on_edit(self) -> None:
        cereal_id = self.get_selected_cereal_id()

        if cereal_id is None or self.editing_cereal:
            return

        self.editing_cereal = True
        self.editing_cereal_id = cereal_id

        self.update_action_states()

        self.statusBar().showMessage("Loading cereal for editing...")

        self.run_worker(
            self.api.get_cereal,
            self.on_edit_loaded,
            self.on_edit_load_error,
            cereal_id
        )


    @Slot(object)
    def on_edit_loaded(self, cereal: dict) -> None:
        if self.closing:
            return
        
        self.editor_dialog = CerealEditor(
            self.manufacturers,
            self.cereal_types,
            cereal=cereal,
            parent=self
        )

        self.editor_dialog.save_requested.connect(
            self.update_cereal
        )

        self.editor_dialog.exec()
        self.editor_dialog.deleteLater()
        self.editor_dialog = None

        self.finish_editing()


    @Slot(dict)
    def update_cereal(self, data: dict) -> None:
        self.run_worker(
            self.api.update_cereal,
            self.on_edit_success,
            self.on_save_error,
            self.editing_cereal_id,
            data
        )


    @Slot(object)
    def on_edit_success(self, cereal: dict) -> None:
        self.editor_dialog.set_loading(False)
        self.editor_dialog.accept()

        self.load_cereals(
            self.current_params,
            success_message=f"Updated {cereal['name']}."
        )


    @Slot(object)
    def on_edit_load_error(self, error: Exception) -> None:
        if self.closing:
            return
        
        self.show_api_error(error)
        self.finish_editing()


    def finish_editing(self) -> None:
        self.editing_cereal = False
        self.editing_cereal_id = None

        self.update_action_states()


    def on_delete(self) -> None:
        cereal_id = self.get_selected_cereal_id()

        if cereal_id is None or self.deleting_cereal:
            return

        row = self.table.selectedItems()[0].row()
        name = self.table.item(row, 0).text()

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

        self.deleting_cereal = True
        self.deleting_cereal_name = name

        self.update_action_states()

        self.statusBar().showMessage(f"Deleting {name}...")

        self.run_worker(
            self.api.delete_cereal,
            self.on_delete_success,
            self.on_delete_error,
            cereal_id
        )


    @Slot(object)
    def on_delete_success(self, result) -> None:
        if self.closing:
            return

        name = self.deleting_cereal_name

        self.load_cereals(
            self.current_params,
            success_message=f"Deleted {name}."
        )

        self.finish_deleting()


    @Slot(object)
    def on_delete_error(self, error: Exception) -> None:
        if self.closing:
            return

        if self.is_session_error(error):
            self.finish_deleting()
            self.request_sign_in(self)
            if self.api.is_authenticated:
                self.statusBar().showMessage("Signed in again. Choose Delete to retry.")
            return

        self.show_api_error(error)
        self.finish_deleting()


    def finish_deleting(self) -> None:
        self.deleting_cereal = False
        self.deleting_cereal_name = None

        self.update_action_states()


    @staticmethod
    def is_session_error(error: Exception) -> bool:
        return isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 401


    def request_sign_in(self, parent: QWidget) -> None:
        self.api.clear_session()
        self.current_user = None
        self.update_action_states()
        self.statusBar().showMessage("Your session has ended. Sign in again.")
        self.show_login_dialog(parent, session_ended=True)


    def get_api_errors(self, error: Exception) -> list[tuple[str, str]]:
        if isinstance(error, httpx.HTTPStatusError):
            try:
                detail = error.response.json().get("detail")

                if isinstance(detail, str):
                    return [("", detail)]

                elif isinstance(detail, list):
                    messages = []

                    for item in detail:
                        if not isinstance(item, dict):
                            continue

                        location = item.get("loc")
                        if not isinstance(location, (list, tuple)):
                            location = ()

                        field = ".".join(
                            str(part)
                            for part in location
                            if part != "body"
                        )

                        messages.append(
                            (field, str(item.get("msg", "Invalid value")))
                        )

                    if messages:
                        return messages

            except (ValueError, AttributeError):
                pass

        return [("", str(error))]


    def show_api_error(self, error: httpx.HTTPError) -> None:
        self.note_connection_error(error)
        message = "\n".join(
            f"{field}: {message}" if field else message
            for field, message in self.get_api_errors(error)
        )
        QMessageBox.warning(
            self,
            "API Error",
            message
        )


    def closeEvent(self, event) -> None:
        self.health_timer.stop()
        if self.thread_pool.waitForDone(0):
            self.closing = True
            self.shutdown_timer.stop()
            event.accept()
            return

        event.ignore()

        if self.closing:
            return

        self.closing = True
        self.details_request_id += 1

        self.centralWidget().setEnabled(False)
        self.statusBar().showMessage(
            "Waiting for background operations to finish..."
        )

        self.shutdown_timer.start()


    @Slot()
    def check_shutdown(self) -> None:
        if self.thread_pool.waitForDone(0):
            self.shutdown_timer.stop()
            self.close()
