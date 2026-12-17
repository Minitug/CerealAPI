from unittest.mock import Mock, patch

import httpx
import pytest

from PySide6.QtWidgets import QDialog, QMessageBox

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
    return widget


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


def test_table_contents(window, cereal):
    assert window.table.rowCount() == 1

    for column, field in enumerate(MainWindow.COLUMNS):
        assert window.table.item(0, column).text() == str(
            cereal[field]
        )


def test_nullable_table_value(window, api, cereal):
    api.get_cereals.return_value = [
        {**cereal, "sugars": None}
    ]

    window.load_cereals()

    column = list(MainWindow.COLUMNS).index("sugars")

    assert window.table.item(0, column).text() == ""


def test_empty_table(window, api):
    api.get_cereals.return_value = []

    window.load_cereals()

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


def test_lookup_error(window, api):
    api.get_manufacturers.side_effect = (
        httpx.ConnectError("Connection failed")
    )

    with patch(f"{MODULE}.QMessageBox.critical") as critical:
        window.load_lookups()

    critical.assert_called_once_with(
        window,
        "API Error",
        "Connection failed"
    )


def test_load_filtered_cereals(window, api):
    params = {
        "fat_eq": "0",
        "sort": "rating",
        "order": "desc"
    }

    window.filter_panel.filters_applied.emit(params)

    api.get_cereals.assert_called_with(params)
    assert window.current_params == params


def test_load_cereals_error(window, api):
    api.get_cereals.side_effect = (
        httpx.ConnectError("Connection failed")
    )

    with patch(f"{MODULE}.QMessageBox.critical") as critical:
        window.load_cereals({"fat_eq": "0"})

    critical.assert_called_once_with(
        window,
        "API Error",
        "Connection failed"
    )

    assert window.table.rowCount() == 1
    assert window.current_params is None


def test_select_cereal(window, api, cereal):
    window.table.selectRow(0)

    api.get_cereal.assert_called_once_with(1)
    api.get_image.assert_called_once_with(1)

    assert window.details.title.text() == cereal["name"]


def test_clear_selection(window):
    window.table.selectRow(0)
    window.table.clearSelection()

    assert window.details.title.text() == "Select a cereal"
    assert window.get_selected_cereal_id() is None


def test_selected_cereal_id(window):
    assert window.get_selected_cereal_id() is None

    window.table.selectRow(0)

    assert window.get_selected_cereal_id() == 1


def test_cereal_details_error(window, api):
    api.get_cereal.side_effect = (
        httpx.ConnectError("Details unavailable")
    )

    window.table.selectRow(0)

    assert (
        window.statusBar().currentMessage()
        == "Details unavailable"
    )

    api.get_image.assert_not_called()


@pytest.mark.parametrize("status_code", [404, 500])
def test_image_http_error(window, api, status_code):
    api.get_image.side_effect = status_error(status_code)

    window.table.selectRow(0)

    assert window.details.image.text() == "No image available"

    expected = (
        "1 cereals loaded."
        if status_code == 404
        else f"HTTP {status_code}"
    )

    assert window.statusBar().currentMessage() == expected


def test_image_connection_error(window, api):
    api.get_image.side_effect = (
        httpx.ConnectError("Image unavailable")
    )

    window.table.selectRow(0)

    assert window.details.image.text() == "No image available"
    assert (
        window.statusBar().currentMessage()
        == "Image unavailable"
    )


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

    assert window.create_button.isEnabled() == authenticated
    assert window.edit_button.isEnabled() == (
        authenticated and selected
    )
    assert window.delete_button.isEnabled() == (
        authenticated and selected
    )


def test_login_success(window, api):
    user = {"user_id": 1, "username": "admin"}

    def login(username, password):
        api.is_authenticated = True
        return user

    api.login.side_effect = login

    with patch(f"{MODULE}.LoginDialog") as dialog_class:
        dialog = dialog_class.return_value
        dialog.exec.return_value = QDialog.DialogCode.Accepted
        dialog.get_credentials.return_value = (
            "admin", "password"
        )

        window.on_login()

    api.login.assert_called_once_with("admin", "password")
    dialog.password.clear.assert_called_once_with()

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
def test_login_error(window, api, error, message):
    api.login.side_effect = error

    with patch(f"{MODULE}.LoginDialog") as dialog_class:
        dialog = dialog_class.return_value

        dialog.exec.side_effect = [
            QDialog.DialogCode.Accepted,
            QDialog.DialogCode.Rejected
        ]

        dialog.get_credentials.return_value = (
            "admin", "password"
        )

        window.on_login()

    dialog.show_error.assert_called_once_with(message)

    assert window.current_user is None
    assert not window.create_button.isEnabled()


def test_logout(window, api):
    authenticate(window, api)

    def logout():
        api.is_authenticated = False

    api.logout.side_effect = logout

    window.on_logout()

    api.logout.assert_called_once_with()

    assert window.current_user is None
    assert window.auth_label.text() == "Not logged in"
    assert not window.create_button.isEnabled()
    assert window.statusBar().currentMessage() == "Logged out."


def test_create_cereal(window, api, cereal):
    authenticate(window, api)

    data = {"name": "New cereal"}
    api.create_cereal.return_value = data

    params = {"sort": "rating", "order": "desc"}
    window.load_cereals(params)

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value
        editor.exec.return_value = QDialog.DialogCode.Accepted
        editor.get_data.return_value = data

        window.on_create()

    editor_class.assert_called_once_with(
        window.manufacturers,
        window.cereal_types,
        parent=window
    )

    api.create_cereal.assert_called_once_with(data)
    api.get_cereals.assert_called_with(params)

    assert window.statusBar().currentMessage() == (
        "Created New cereal."
    )


def test_create_cancelled(window, api):
    authenticate(window, api)

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor_class.return_value.exec.return_value = (
            QDialog.DialogCode.Rejected
        )

        window.on_create()

    api.create_cereal.assert_not_called()


def test_create_error(window, api):
    authenticate(window, api)

    api.create_cereal.side_effect = status_error(
        409,
        json={"detail": "Cereal already exists."}
    )

    with (
        patch(f"{MODULE}.CerealEditor") as editor_class,
        patch(f"{MODULE}.QMessageBox.warning") as warning
    ):
        editor = editor_class.return_value

        editor.exec.side_effect = [
            QDialog.DialogCode.Accepted,
            QDialog.DialogCode.Rejected
        ]

        editor.get_data.return_value = {"name": "Duplicate"}

        window.on_create()

    warning.assert_called_once_with(
        window,
        "API Error",
        "Cereal already exists."
    )


def test_edit_cereal(window, api, cereal):
    authenticate(window, api)
    window.table.selectRow(0)

    data = {"name": "Updated cereal"}
    api.update_cereal.return_value = data

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor = editor_class.return_value
        editor.exec.return_value = QDialog.DialogCode.Accepted
        editor.get_data.return_value = data

        window.on_edit()

    editor_class.assert_called_once_with(
        window.manufacturers,
        window.cereal_types,
        cereal=cereal,
        parent=window
    )

    api.update_cereal.assert_called_once_with(1, data)
    api.get_cereals.assert_called_with(None)

    assert window.statusBar().currentMessage() == (
        "Updated Updated cereal."
    )


def test_edit_without_selection(window, api):
    window.on_edit()

    api.get_cereal.assert_not_called()
    api.update_cereal.assert_not_called()


def test_edit_cancelled(window, api):
    authenticate(window, api)
    window.table.selectRow(0)

    with patch(f"{MODULE}.CerealEditor") as editor_class:
        editor_class.return_value.exec.return_value = (
            QDialog.DialogCode.Rejected
        )

        window.on_edit()

    api.update_cereal.assert_not_called()


def test_edit_lookup_error(window, api):
    authenticate(window, api)
    window.table.selectRow(0)

    api.get_cereal.side_effect = status_error(
        404,
        json={"detail": "Cereal not found."}
    )

    with patch(f"{MODULE}.QMessageBox.warning") as warning:
        window.on_edit()

    warning.assert_called_once_with(
        window,
        "API Error",
        "Cereal not found."
    )

    api.update_cereal.assert_not_called()


def test_update_error(window, api):
    authenticate(window, api)
    window.table.selectRow(0)

    api.update_cereal.side_effect = status_error(
        409,
        json={"detail": "Cereal already exists."}
    )

    with (
        patch(f"{MODULE}.CerealEditor") as editor_class,
        patch(f"{MODULE}.QMessageBox.warning") as warning
    ):
        editor = editor_class.return_value

        editor.exec.side_effect = [
            QDialog.DialogCode.Accepted,
            QDialog.DialogCode.Rejected
        ]

        editor.get_data.return_value = {"name": "Duplicate"}

        window.on_edit()

    warning.assert_called_once_with(
        window,
        "API Error",
        "Cereal already exists."
    )


def test_delete_cereal(window, api):
    authenticate(window, api)
    window.table.selectRow(0)

    api.get_cereals.return_value = []

    with patch(
        f"{MODULE}.QMessageBox.question",
        return_value=QMessageBox.StandardButton.Yes
    ):
        window.on_delete()

    api.delete_cereal.assert_called_once_with(1)

    assert window.table.rowCount() == 0
    assert window.statusBar().currentMessage() == (
        "Deleted 100% Bran."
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


def test_delete_error(window, api):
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