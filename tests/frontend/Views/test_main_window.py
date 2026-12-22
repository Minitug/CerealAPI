from threading import Event
from unittest.mock import Mock, patch

import httpx
import pytest

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QDialog, QHeaderView, QMessageBox

from frontend.Services.api_client import ApiClient
from frontend.Views.main_window import MainWindow


MODULE = "frontend.Views.main_window"


@pytest.fixture
def cereal():
    return {
        "cereal_id": 1,
        "name": "100% Bran",
        "manufacturer_id": 2,
        "manufacturer_name": "Nabisco",
        "cereal_type_id": 1,
        "cereal_type_name": "Cold",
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
def api(cereal):
    client = Mock(spec=ApiClient)

    client.is_authenticated = False

    client.get_manufacturers.return_value = [
        {"manufacturer_id": 2, "name": "Nabisco"}
    ]

    client.get_cereal_types.return_value = [
        {"cereal_type_id": 1, "name": "Cold"}
    ]

    client.get_cereals.return_value = [cereal]
    client.get_cereal.return_value = cereal
    client.get_image.return_value = None

    return client


@pytest.fixture
def window(qtbot, api):
    widget = MainWindow(api)
    qtbot.addWidget(widget)

    qtbot.waitUntil(
        lambda: (
            not widget.loading_cereals
            and not widget.checking_backend
            and bool(widget.manufacturers)
            and bool(widget.cereal_types)
        ),
        timeout=5000
    )

    yield widget

    widget.closing = True
    widget.thread_pool.waitForDone()


def status_error(status_code, **kwargs):
    request = httpx.Request(
        "GET",
        "http://localhost:8000/api/cereals"
    )

    response = httpx.Response(
        status_code,
        request=request,
        **kwargs
    )

    return httpx.HTTPStatusError(
        f"HTTP {status_code}",
        request=request,
        response=response
    )


def authenticate(window, api):
    api.is_authenticated = True
    window.current_user = {
        "user_id": 1,
        "username": "admin"
    }
    window.update_action_states()


def test_initial_state(window):
    assert window.windowTitle() == "Cereal API"
    assert window.current_user is None
    assert window.current_params is None
    assert window.auth_label.text() == "Not logged in"


def test_initial_api_calls(window, api):
    api.get_manufacturers.assert_called_once_with()
    api.get_cereal_types.assert_called_once_with()
    api.get_cereals.assert_called_once_with(None)


def test_table_headers(window):
    headers = [
        window.table.horizontalHeaderItem(index).text()
        for index in range(window.table.columnCount())
    ]

    assert headers == list(MainWindow.COLUMNS.values())
    assert headers[0] == "Name"
    assert "ID" not in headers


def test_table_contents(window, cereal):
    assert window.table.rowCount() == 1
    assert window.table.item(0, 0).data(Qt.ItemDataRole.UserRole) == cereal["cereal_id"]

    for column, field in enumerate(MainWindow.COLUMNS):
        item = window.table.item(0, column)
        assert item.text() == ("68.40" if field == "rating" else str(cereal[field]))
        if field in MainWindow.NUMERIC_COLUMNS:
            assert item.textAlignment() & Qt.AlignmentFlag.AlignRight


def test_column_widths_are_resizable_and_preserved_on_refresh(window, qtbot):
    window.show()
    qtbot.waitUntil(lambda: window.columns_fitted, timeout=5000)
    column = list(MainWindow.COLUMNS).index("cereal_type_name")
    header = window.table.horizontalHeader()
    assert header.sectionResizeMode(column) == QHeaderView.ResizeMode.Interactive
    assert header.sectionResizeMode(0) == QHeaderView.ResizeMode.Interactive
    fitted_width = window.table.columnWidth(column)
    assert fitted_width >= window.table.sizeHintForColumn(column) + 8
    initial_widths = [
        window.table.columnWidth(index) for index in range(window.table.columnCount())
    ]
    assert header.length() >= window.table.viewport().width()

    window.auto_fit_button.click()
    assert initial_widths == [
        window.table.columnWidth(index) for index in range(window.table.columnCount())
    ]

    custom_width = fitted_width + 50
    window.table.setColumnWidth(column, custom_width)
    window.load_cereals()
    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)
    assert window.table.columnWidth(column) == custom_width
    custom_name_width = window.table.columnWidth(0)
    window.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
    qtbot.waitUntil(window.table.verticalScrollBar().isVisible, timeout=5000)
    assert window.table.columnWidth(0) == custom_name_width
    assert window.table.columnWidth(column) == custom_width

    window.auto_fit_button.click()
    assert window.table.columnWidth(column) == fitted_width
    assert header.length() >= window.table.viewport().width()


def test_initial_auto_fit_accounts_for_vertical_scrollbar(api, cereal, qtbot):
    api.get_cereals.return_value = [
        {**cereal, "cereal_id": index} for index in range(1, 101)
    ]
    window = MainWindow(api)
    qtbot.addWidget(window)
    window.show()
    try:
        header = window.table.horizontalHeader()

        def table_fills_viewport():
            return (
                header.length() == window.table.viewport().width()
                and not window.table.horizontalScrollBar().isVisible()
            )

        qtbot.waitUntil(
            lambda: (
                window.columns_fitted
                and window.table.verticalScrollBar().isVisible()
                and table_fills_viewport()
            ),
            timeout=5000
        )

        window.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        qtbot.waitUntil(table_fills_viewport, timeout=5000)
        window.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        qtbot.waitUntil(table_fills_viewport, timeout=5000)
    finally:
        window.closing = True
        window.thread_pool.waitForDone()


def test_nullable_table_value(window, api, cereal, qtbot):
    api.get_cereals.return_value = [
        {**cereal, "sugars": None}
    ]

    window.load_cereals()

    qtbot.waitUntil(
        lambda: not window.loading_cereals,
        timeout=5000
    )

    column = list(MainWindow.COLUMNS).index("sugars")

    assert window.table.item(0, column).text() == ""


def test_empty_table(window, api, qtbot):
    api.get_cereals.return_value = []

    window.load_cereals()

    qtbot.waitUntil(
        lambda: not window.loading_cereals,
        timeout=5000
    )

    assert window.table.rowCount() == 0
    assert (
        window.statusBar().currentMessage()
        == "0 cereals loaded."
    )


def test_lookup_population(window, api):
    assert window.manufacturers == (
        api.get_manufacturers.return_value
    )

    assert window.cereal_types == (
        api.get_cereal_types.return_value
    )

    assert window.filter_panel.manufacturer.count() == 2
    assert window.filter_panel.cereal_type.count() == 2


def test_retry_lookups_after_startup_failure(api, qtbot):
    api.get_manufacturers.side_effect = httpx.ConnectError("Connection failed")
    api.get_cereals.side_effect = httpx.ConnectError("Connection failed")

    with patch(f"{MODULE}.QMessageBox.critical"):
        window = MainWindow(api)
        qtbot.addWidget(window)
        qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    authenticate(window, api)

    retry = window.retry_loading_button
    qtbot.waitUntil(
        lambda: not retry.isHidden() and retry.isEnabled(),
        timeout=5000
    )
    assert retry.isEnabled()
    assert "Connection failed" in retry.toolTip()
    assert window.table.isEnabled()
    assert window.table.rowCount() == 0
    assert not window.filter_panel.isEnabled()
    assert not window.create_button.isEnabled()

    api.get_manufacturers.side_effect = httpx.ConnectError("Still offline")
    with patch(f"{MODULE}.QMessageBox.critical"):
        retry.click()
        qtbot.waitUntil(retry.isEnabled, timeout=5000)
    assert not retry.isHidden()
    assert "Still offline" in retry.toolTip()

    retry_started = Event()
    release_retry = Event()

    def get_manufacturers():
        retry_started.set()
        release_retry.wait()
        return api.get_manufacturers.return_value

    api.get_manufacturers.reset_mock()
    api.get_manufacturers.side_effect = get_manufacturers
    api.get_cereals.reset_mock()
    api.get_cereals.side_effect = None

    try:
        retry.click()
        qtbot.waitUntil(retry_started.is_set, timeout=5000)
        assert not retry.isEnabled()
        retry.click()
        window.load_lookups()
    finally:
        release_retry.set()

    qtbot.waitUntil(
        lambda: retry.isHidden() and not window.loading_cereals,
        timeout=5000
    )
    qtbot.waitUntil(lambda: window.thread_pool.waitForDone(0), timeout=5000)
    api.get_manufacturers.assert_called_once_with()
    api.get_cereal_types.assert_called_once_with()
    api.get_cereals.assert_called_once_with(None)
    assert window.table.rowCount() == 1
    assert window.filter_panel.isEnabled()
    assert window.create_button.isEnabled()


def test_backend_health_recovery_leaves_failed_load_available(window, api, qtbot):
    assert window.backend_status.isHidden()
    window.note_connection_error(httpx.ConnectError("Unrelated connection failure"))
    assert window.backend_status.isHidden()
    assert not window.health_timer.isActive()
    api.check_health.assert_not_called()
    api.get_cereals.reset_mock()
    api.get_cereals.side_effect = httpx.ConnectError("Connection failed")

    with patch(f"{MODULE}.QMessageBox.critical"):
        window.load_cereals()
        qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    assert window.backend_status.accessibleName() == "Backend unavailable"
    assert not window.backend_status.isHidden()
    assert window.health_timer.isActive()

    api.check_health.side_effect = httpx.ConnectError("Still offline")
    window.health_timer.timeout.emit()
    qtbot.waitUntil(window.health_timer.isActive, timeout=5000)

    probe_started = Event()
    release_probe = Event()

    def check_health():
        probe_started.set()
        release_probe.wait()

    api.check_health.reset_mock()
    api.check_health.side_effect = check_health

    try:
        window.health_timer.timeout.emit()
        qtbot.waitUntil(probe_started.is_set, timeout=5000)
        assert not window.health_timer.isActive()
        window.check_backend()
    finally:
        release_probe.set()

    qtbot.waitUntil(lambda: not window.checking_backend, timeout=5000)
    qtbot.waitUntil(lambda: window.thread_pool.waitForDone(0), timeout=5000)
    api.check_health.assert_called_once_with()
    api.get_cereals.assert_called_once_with(None)
    assert window.backend_status.accessibleName() == "Backend reachable"
    assert not window.backend_status.isHidden()
    assert not window.health_timer.isActive()
    assert not window.retry_loading_button.isHidden()
    assert window.table.rowCount() == 1

    api.get_cereals.side_effect = None
    window.retry_loading_button.click()
    qtbot.waitUntil(window.retry_loading_button.isHidden, timeout=5000)
    assert window.backend_status.isHidden()
    assert not window.health_timer.isActive()


def test_load_filtered_cereals(window, api, qtbot):
    params = {
        "fat_eq": "0",
        "sort": "rating",
        "order": "desc"
    }

    window.filter_panel.filters_applied.emit(params)

    qtbot.waitUntil(
        lambda: not window.loading_cereals,
        timeout=5000
    )

    api.get_cereals.assert_called_with(params)
    assert window.current_params == params


@pytest.mark.parametrize(
    "params,success_message",
    [(None, None), ({"fat_eq": "0"}, "Created New cereal.")]
)
def test_retry_cereal_load_after_error(window, api, qtbot, params, success_message):
    previous_params = {"sort": "name", "order": "asc"}
    window.load_cereals(previous_params)
    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    api.get_cereals.side_effect = (
        httpx.ConnectError("Connection failed")
    )

    with patch(f"{MODULE}.QMessageBox.critical") as critical:
        window.load_cereals(params, success_message)

        qtbot.waitUntil(
            lambda: not window.loading_cereals,
            timeout=5000
        )

    critical.assert_called_once_with(
        window,
        "API Error",
        "Connection failed"
    )

    assert window.table.rowCount() == 1
    assert window.current_params == previous_params
    message = "Could not refresh the cereal list."
    if success_message is not None:
        message = f"{success_message} {message}"
    assert window.statusBar().currentMessage() == message

    retry = window.retry_loading_button
    assert not retry.isHidden()
    assert retry.isEnabled()
    api.get_manufacturers.reset_mock()
    api.get_cereals.reset_mock()
    api.get_cereals.side_effect = None
    api.get_cereals.return_value = []

    retry.click()
    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    api.get_manufacturers.assert_not_called()
    api.get_cereals.assert_called_once_with(params)
    assert window.current_params == params
    assert window.table.rowCount() == 0
    assert retry.isHidden()
    message = "0 cereals loaded."
    if success_message is not None:
        message = f"{success_message} {message}"
    assert window.statusBar().currentMessage() == message


def test_loading_cereals_blocks_duplicate_refresh(window, api, qtbot):
    worker_started = Event()
    release_worker = Event()
    params = {"sort": "rating", "order": "desc"}
    cereals = api.get_cereals.return_value
    api.get_cereals.reset_mock()
    authenticate(window, api)

    def get_cereals(params):
        worker_started.set()
        release_worker.wait()
        return cereals

    api.get_cereals.side_effect = get_cereals

    try:
        window.load_cereals(params)
        qtbot.waitUntil(worker_started.is_set, timeout=5000)

        assert not window.table.isEnabled()
        assert not window.filter_panel.isEnabled()
        assert not window.create_button.isEnabled()
        assert window.statusBar().currentMessage() == "Loading cereals..."

        window.load_cereals({"sort": "name", "order": "asc"})
    finally:
        release_worker.set()

    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)
    qtbot.waitUntil(lambda: window.thread_pool.waitForDone(0), timeout=5000)

    api.get_cereals.assert_called_once_with(params)
    assert window.current_params == params
    assert window.table.isEnabled()
    assert window.filter_panel.isEnabled()
    assert window.create_button.isEnabled()
    assert window.statusBar().currentMessage() == "1 cereals loaded."


def test_select_cereal(window, api, cereal, qtbot):
    window.table.selectRow(0)

    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage()
        == "Cereal details loaded.",
        timeout=5000
    )

    api.get_cereal.assert_called_once_with(1)
    api.get_image.assert_called_once_with(1)

    assert window.details.title.text() == cereal["name"]


@pytest.mark.parametrize("delayed_response", ["details", "image"])
def test_stale_selection_result(window, api, cereal, qtbot, delayed_response):
    previous_request_started = Event()
    release_previous_request = Event()
    current_cereal = {**cereal, "cereal_id": 2, "name": "Current cereal"}

    def get_cereal(cereal_id):
        if cereal_id == 2:
            return current_cereal
        if delayed_response == "details":
            previous_request_started.set()
            release_previous_request.wait()
        return cereal

    def get_image(cereal_id):
        if cereal_id == 1 and delayed_response == "image":
            previous_request_started.set()
            release_previous_request.wait()
            raise httpx.ConnectError("Previous image unavailable")
        return None

    api.get_cereal.side_effect = get_cereal
    api.get_image.side_effect = get_image
    api.get_cereals.return_value = [cereal, current_cereal]
    window.thread_pool.setMaxThreadCount(2)
    window.load_cereals()
    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    try:
        window.table.selectRow(0)
        qtbot.waitUntil(previous_request_started.is_set, timeout=5000)

        window.table.selectRow(1)
        qtbot.waitUntil(
            lambda: window.details.title.text() == current_cereal["name"]
            and window.statusBar().currentMessage() == "Cereal details loaded.",
            timeout=5000
        )
    finally:
        release_previous_request.set()

    qtbot.waitUntil(lambda: window.thread_pool.waitForDone(0), timeout=5000)
    # Deliver the worker's queued result before checking the final UI.
    QCoreApplication.sendPostedEvents(window, QEvent.Type.MetaCall)

    assert window.details.title.text() == current_cereal["name"]
    assert window.statusBar().currentMessage() == "Cereal details loaded."


def test_clear_selection(window, qtbot):
    window.table.selectRow(0)

    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage()
        == "Cereal details loaded.",
        timeout=5000
    )

    window.table.clearSelection()

    assert window.details.title.text() == "Select a cereal"
    assert window.get_selected_cereal_id() is None


def test_selected_cereal_id(window):
    assert window.get_selected_cereal_id() is None

    window.table.selectRow(0)

    assert window.get_selected_cereal_id() == 1


def test_cereal_details_error(window, api, qtbot):
    api.get_cereal.side_effect = (
        httpx.ConnectError("Details unavailable")
    )

    window.table.selectRow(0)

    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage()
        == "Details unavailable",
        timeout=5000
    )

    api.get_image.assert_not_called()


@pytest.mark.parametrize("status_code", [404, 500])
def test_image_http_error(window, api, status_code, qtbot):
    api.get_image.side_effect = status_error(status_code)

    window.table.selectRow(0)

    expected = (
        "Cereal details loaded."
        if status_code == 404
        else f"HTTP {status_code}"
    )

    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage() == expected,
        timeout=5000
    )

    assert window.details.image.text() == "No image available"


def test_image_connection_error(window, api, qtbot):
    api.get_image.side_effect = (
        httpx.ConnectError("Image unavailable")
    )

    window.table.selectRow(0)

    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage()
        == "Image unavailable",
        timeout=5000
    )

    assert window.details.image.text() == "No image available"


@pytest.mark.parametrize(
    "authenticated,selected",
    [
        (False, False),
        (False, True),
        (True, False),
        (True, True)
    ]
)
def test_action_states(window, api, authenticated, selected):
    api.is_authenticated = authenticated

    if selected:
        window.table.selectRow(0)

    window.update_action_states()

    assert window.login_button.isHidden() == authenticated
    assert window.logout_button.isHidden() == (
        not authenticated
    )

    assert window.create_button.isHidden() == (not authenticated)
    assert window.edit_button.isHidden() == (not authenticated)
    assert window.delete_button.isHidden() == (not authenticated)
    assert window.create_button.isEnabled() == authenticated
    assert window.edit_button.isEnabled() == (
        authenticated and selected
    )
    assert window.delete_button.isEnabled() == (
        authenticated and selected
    )


def test_details_id_visibility_updates_for_selected_cereal(window, api, cereal, qtbot):
    window.table.selectRow(0)
    qtbot.waitUntil(
        lambda: window.details.title.text() == cereal["name"], timeout=5000
    )
    id_label = window.details.labels["cereal_id"]
    id_caption = window.details.form.labelForField(id_label)
    assert id_label.isHidden() and id_caption.isHidden()

    authenticate(window, api)
    assert not id_label.isHidden() and not id_caption.isHidden()
    assert id_label.text() == str(cereal["cereal_id"])

    api.logout.side_effect = lambda: setattr(api, "is_authenticated", False)
    window.on_logout()
    qtbot.waitUntil(lambda: not window.logging_out, timeout=5000)
    assert id_label.isHidden() and id_caption.isHidden()
    assert window.details.title.text() == cereal["name"]
    api.get_cereal.assert_called_once_with(cereal["cereal_id"])


def test_login_success(window, api, qtbot):
    user = {"user_id": 1, "username": "admin"}

    def login(username, password):
        api.is_authenticated = True
        return user

    api.login.side_effect = login

    with patch(f"{MODULE}.LoginDialog") as dialog_class:
        dialog = dialog_class.return_value

        def exec_dialog():
            submit_login = dialog.login_requested.connect.call_args.args[0]
            submit_login("admin", "password")
            qtbot.waitUntil(lambda: dialog.accept.called, timeout=5000)
            return QDialog.DialogCode.Accepted

        dialog.exec.side_effect = exec_dialog

        window.on_login()

    api.login.assert_called_once_with("admin", "password")
    dialog.password.clear.assert_called_once_with()
    dialog.set_loading.assert_called_once_with(False)
    dialog.accept.assert_called_once_with()

    assert window.current_user == user
    assert window.auth_label.text() == "Logged in as admin"
    assert window.create_button.isEnabled()
    assert window.statusBar().currentMessage() == (
        "Login successful."
    )


def test_login_cancelled(window, api):
    with patch(f"{MODULE}.LoginDialog") as dialog_class:
        dialog_class.return_value.exec.return_value = (
            QDialog.DialogCode.Rejected
        )

        window.on_login()

    api.login.assert_not_called()
    assert window.current_user is None


@pytest.mark.parametrize(
    "error,message",
    [
        (
            status_error(401),
            "Invalid username or password."
        ),
        (
            status_error(500),
            "HTTP 500"
        ),
        (
            httpx.ConnectError("Connection failed"),
            "Connection failed"
        )
    ]
)
def test_login_error(window, api, qtbot, error, message):
    api.login.side_effect = error

    with patch(f"{MODULE}.LoginDialog") as dialog_class:
        dialog = dialog_class.return_value


        def exec_dialog():
            submit_login = dialog.login_requested.connect.call_args.args[0]
            submit_login("admin", "password")
            qtbot.waitUntil(lambda: dialog.show_error.called, timeout=5000)
            return QDialog.DialogCode.Rejected

        dialog.exec.side_effect = exec_dialog

        window.on_login()

    api.login.assert_called_once_with("admin", "password")
    dialog.show_error.assert_called_once_with(message)
    dialog.set_loading.assert_called_once_with(False)
    dialog.accept.assert_not_called()

    assert window.current_user is None
    assert not window.create_button.isEnabled()


@pytest.mark.parametrize("fails", [False, True])
def test_logout(window, api, qtbot, fails):
    authenticate(window, api)

    def logout():
        api.is_authenticated = False
        if fails:
            raise httpx.ConnectError("Connection failed")

    api.logout.side_effect = logout

    window.on_logout()
    qtbot.waitUntil(lambda: not window.logging_out, timeout=5000)

    api.logout.assert_called_once_with()

    assert window.current_user is None
    assert window.auth_label.text() == "Not logged in"
    assert not window.create_button.isEnabled()
    expected = (
        "Signed out locally. Could not confirm server logout." if fails else "Logged out."
    )
    assert window.statusBar().currentMessage() == expected


def test_create_cereal(window, api, qtbot):
    authenticate(window, api)

    data = {"name": "New cereal"}
    api.create_cereal.return_value = data

    params = {"sort": "rating", "order": "desc"}
    window.load_cereals(params)
    qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)
    api.get_cereals.reset_mock()

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value

        def exec_editor():
            submit_save = editor.save_requested.connect.call_args.args[0]
            submit_save(data)
            qtbot.waitUntil(lambda: editor.accept.called, timeout=5000)
            return QDialog.DialogCode.Accepted

        editor.exec.side_effect = exec_editor

        window.on_create()
        qtbot.waitUntil(lambda: not window.loading_cereals, timeout=5000)

    editor_class.assert_called_once_with(
        window.manufacturers,
        window.cereal_types,
        parent=window
    )

    api.create_cereal.assert_called_once_with(data)
    editor.set_loading.assert_called_once_with(False)
    editor.accept.assert_called_once_with()
    api.get_cereals.assert_called_once_with(params)

    assert window.statusBar().currentMessage() == (
        "Created New cereal. 1 cereals loaded."
    )


def test_create_cancelled(window, api):
    authenticate(window, api)

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor_class.return_value.exec.return_value = (
            QDialog.DialogCode.Rejected
        )

        window.on_create()

    api.create_cereal.assert_not_called()


def test_create_error(window, api, qtbot):
    authenticate(window, api)

    api.create_cereal.side_effect = status_error(
        409,
        json={"detail": "Cereal already exists."}
    )

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value

        data = {"name": "Duplicate"}

        def exec_editor():
            submit_save = editor.save_requested.connect.call_args.args[0]
            submit_save(data)
            qtbot.waitUntil(lambda: editor.show_save_errors.called, timeout=5000)
            return QDialog.DialogCode.Rejected

        editor.exec.side_effect = exec_editor

        window.on_create()

    api.create_cereal.assert_called_once_with(data)
    editor.set_loading.assert_called_once_with(False)
    editor.accept.assert_not_called()
    editor.show_save_errors.assert_called_once_with(
        [("", "Cereal already exists.")]
    )


@pytest.mark.parametrize("signs_in", [False, True])
def test_expired_session_keeps_editor_open(window, api, qtbot, signs_in):
    authenticate(window, api)
    user = window.current_user
    data = {"name": "Unsaved cereal"}
    api.create_cereal.side_effect = status_error(401)
    api.clear_session.side_effect = lambda: setattr(api, "is_authenticated", False)

    def login(username, password):
        api.is_authenticated = True
        return user

    api.login.side_effect = login

    with (
        patch(f"{MODULE}.CerealEditor") as editor_class,
        patch(f"{MODULE}.LoginDialog") as login_class
    ):
        editor = editor_class.return_value
        dialog = login_class.return_value

        def exec_login():
            assert window.current_user is None
            assert not api.is_authenticated
            assert window.editor_dialog is editor
            if signs_in:
                dialog.login_requested.connect.call_args.args[0]("admin", "password")
                qtbot.waitUntil(lambda: dialog.accept.called, timeout=5000)

        def exec_editor():
            editor.save_requested.connect.call_args.args[0](data)
            qtbot.waitUntil(lambda: editor.show_save_errors.called, timeout=5000)
            editor.accept.assert_not_called()
            editor.set_cereal.assert_not_called()

        dialog.exec.side_effect = exec_login
        editor.exec.side_effect = exec_editor
        window.on_create()

    login_class.assert_called_once_with(editor)
    api.clear_session.assert_called_once_with()
    api.create_cereal.assert_called_once_with(data)
    assert window.current_user == (user if signs_in else None)
    assert api.is_authenticated == signs_in
    message = (
        "Signed in again. Click Save to retry."
        if signs_in else "Your session has ended. Sign in again to save."
    )
    editor.show_save_errors.assert_called_once_with([("", message)])


def test_edit_cereal(window, api, cereal, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    data = {"name": "Updated cereal"}
    api.update_cereal.return_value = data
    api.get_cereals.reset_mock()

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value

        def exec_editor():
            submit_save = editor.save_requested.connect.call_args.args[0]
            submit_save(data)
            qtbot.waitUntil(lambda: editor.accept.called, timeout=5000)
            return QDialog.DialogCode.Accepted

        editor.exec.side_effect = exec_editor

        window.on_edit()
        qtbot.waitUntil(
            lambda: not window.editing_cereal and not window.loading_cereals,
            timeout=5000
        )

    editor_class.assert_called_once_with(
        window.manufacturers,
        window.cereal_types,
        cereal=cereal,
        parent=window
    )

    api.update_cereal.assert_called_once_with(1, data)
    editor.set_loading.assert_called_once_with(False)
    editor.accept.assert_called_once_with()
    api.get_cereals.assert_called_once_with(None)

    assert window.statusBar().currentMessage() == (
        "Updated Updated cereal. 1 cereals loaded."
    )


def test_edit_without_selection(window, api):
    window.on_edit()

    api.get_cereal.assert_not_called()
    api.update_cereal.assert_not_called()


def test_edit_cancelled(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor_class.return_value.exec.return_value = (
            QDialog.DialogCode.Rejected
        )

        window.on_edit()
        qtbot.waitUntil(lambda: not window.editing_cereal, timeout=5000)

    editor_class.return_value.exec.assert_called_once_with()
    api.update_cereal.assert_not_called()


def test_edit_lookup_error(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    api.get_cereal.side_effect = status_error(
        404,
        json={"detail": "Cereal not found."}
    )

    with patch(f"{MODULE}.QMessageBox.warning") as warning:
        window.on_edit()
        qtbot.waitUntil(lambda: not window.editing_cereal, timeout=5000)

    warning.assert_called_once_with(
        window,
        "API Error",
        "Cereal not found."
    )

    api.update_cereal.assert_not_called()


def test_update_error(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    api.update_cereal.side_effect = status_error(
        422,
        json={"detail": [
            {"loc": ["body", "name"], "msg": "Choose a different name."}
        ]}
    )

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value

        data = {"name": "Duplicate"}

        def exec_editor():
            submit_save = editor.save_requested.connect.call_args.args[0]
            submit_save(data)
            qtbot.waitUntil(lambda: editor.show_save_errors.called, timeout=5000)
            return QDialog.DialogCode.Rejected

        editor.exec.side_effect = exec_editor

        window.on_edit()
        qtbot.waitUntil(lambda: not window.editing_cereal, timeout=5000)

    api.update_cereal.assert_called_once_with(1, data)
    editor.set_loading.assert_called_once_with(False)
    editor.accept.assert_not_called()
    editor.show_save_errors.assert_called_once_with(
        [("name", "Choose a different name.")]
    )


def test_delete_cereal(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    api.get_cereals.return_value = []

    with patch(
        f"{MODULE}.QMessageBox.question",
        return_value=QMessageBox.StandardButton.Yes
    ):
        window.on_delete()
        qtbot.waitUntil(
            lambda: not window.deleting_cereal and not window.loading_cereals,
            timeout=5000
        )

    api.delete_cereal.assert_called_once_with(1)

    assert window.table.rowCount() == 0
    assert window.statusBar().currentMessage() == (
        "Deleted 100% Bran. 0 cereals loaded."
    )


def test_delete_cancelled(window, api):
    authenticate(window, api)
    window.table.selectRow(0)

    with patch(
        f"{MODULE}.QMessageBox.question",
        return_value=QMessageBox.StandardButton.No
    ):
        window.on_delete()

    api.delete_cereal.assert_not_called()


def test_delete_without_selection(window, api):
    window.on_delete()

    api.delete_cereal.assert_not_called()


def test_expired_session_does_not_repeat_delete(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)
    api.delete_cereal.side_effect = status_error(401)
    api.clear_session.side_effect = lambda: setattr(api, "is_authenticated", False)

    with (
        patch(f"{MODULE}.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes),
        patch(f"{MODULE}.LoginDialog") as login_class
    ):
        window.on_delete()
        qtbot.waitUntil(lambda: login_class.return_value.exec.called, timeout=5000)

    login_class.assert_called_once_with(window)
    api.delete_cereal.assert_called_once_with(1)
    api.clear_session.assert_called_once_with()
    assert window.current_user is None
    assert not window.deleting_cereal
    assert window.table.rowCount() == 1


def test_delete_error(window, api, qtbot):
    authenticate(window, api)
    window.table.selectRow(0)

    api.delete_cereal.side_effect = status_error(
        404,
        json={"detail": "Cereal not found."}
    )

    with (
        patch(
            f"{MODULE}.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes
        ),
        patch(f"{MODULE}.QMessageBox.warning") as warning
    ):
        window.on_delete()
        qtbot.waitUntil(lambda: not window.deleting_cereal, timeout=5000)

    api.delete_cereal.assert_called_once_with(1)
    warning.assert_called_once_with(
        window,
        "API Error",
        "Cereal not found."
    )

    assert window.table.rowCount() == 1


@pytest.mark.parametrize(
    "error,expected",
    [
        (
            httpx.ConnectError("Connection failed"),
            "Connection failed"
        ),
        (
            status_error(
                409,
                json={"detail": "Duplicate cereal."}
            ),
            "Duplicate cereal."
        ),
        (
            status_error(
                422,
                json={
                    "detail": [
                        {
                            "loc": ["body", "calories"],
                            "msg": "Must be non-negative"
                        },
                        {
                            "loc": ["body", "name"],
                            "msg": "Field required"
                        }
                    ]
                }
            ),
            "calories: Must be non-negative\n"
            "name: Field required"
        ),
        (
            status_error(500, text="Internal server error"),
            "HTTP 500"
        ),
        (
            status_error(500, json=[]),
            "HTTP 500"
        ),
        (
            status_error(500, json={"detail": 123}),
            "HTTP 500"
        )
    ]
)
def test_show_api_error(window, error, expected):
    with patch(f"{MODULE}.QMessageBox.warning") as warning:
        window.show_api_error(error)

    warning.assert_called_once_with(
        window,
        "API Error",
        expected
    )


def test_close_waits_for_background_worker(window, api, qtbot):
    worker_started = Event()
    release_worker = Event()

    def get_cereals(params):
        worker_started.set()
        release_worker.wait()
        return []

    api.get_cereals.side_effect = get_cereals
    window.show()
    window.failed_cereal_load = (None, None)
    window.note_connection_error(httpx.ConnectError("Connection failed"))
    assert window.health_timer.isActive()

    try:
        window.load_cereals()
        qtbot.waitUntil(worker_started.is_set, timeout=5000)

        assert not window.close()
        assert not window.health_timer.isActive()
        assert window.isVisible()
        assert not window.centralWidget().isEnabled()
        assert window.statusBar().currentMessage() == (
            "Waiting for background operations to finish..."
        )

        with qtbot.waitSignal(window.shutdown_timer.timeout, timeout=5000):
            pass

        assert window.isVisible()
    finally:
        release_worker.set()

    qtbot.waitUntil(window.isHidden, timeout=5000)
    assert not window.shutdown_timer.isActive()
