import pytest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit

from frontend.Widgets.login_dialog import LoginDialog


@pytest.fixture
def login_dialog(qtbot):
    dialog = LoginDialog()
    qtbot.addWidget(dialog)
    dialog.show()
    return dialog


def test_initial_state(login_dialog):
    assert login_dialog.username.text() == ""
    assert login_dialog.password.text() == ""
    assert not login_dialog.login_button.isEnabled()
    assert login_dialog.error_label.isHidden()


def test_password_masked(login_dialog):
    assert (
        login_dialog.password.echoMode()
        == QLineEdit.EchoMode.Password
    )


@pytest.mark.parametrize(
    "username,password,expected",
    [
        ("", "", False),
        ("admin", "", False),
        ("", "password", False),
        ("   ", "password", False),
        ("admin", "password", True),
        (" admin ", "password", True),
        ("admin", " ", True)
    ]
)
def test_input_validation(
    login_dialog, username, password, expected
):
    login_dialog.username.setText(username)
    login_dialog.password.setText(password)

    assert login_dialog.login_button.isEnabled() == expected


def test_get_credentials(login_dialog):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("password")

    assert login_dialog.get_credentials() == (
        "admin",
        "password"
    )


def test_credential_whitespace(login_dialog):
    login_dialog.username.setText("  admin  ")
    login_dialog.password.setText("  password  ")

    assert login_dialog.get_credentials() == (
        "admin",
        "  password  "
    )


def test_show_error(login_dialog):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("wrong-password")

    login_dialog.show_error("Invalid username or password.")

    assert login_dialog.username.text() == "admin"
    assert login_dialog.password.text() == ""
    assert not login_dialog.login_button.isEnabled()
    assert not login_dialog.error_label.isHidden()
    assert (
        login_dialog.error_label.text()
        == "Invalid username or password."
    )


@pytest.mark.parametrize("field", ["username", "password"])
def test_error_hidden_on_input(login_dialog, field):
    login_dialog.username.setText("admin")
    login_dialog.show_error("Invalid credentials.")

    getattr(login_dialog, field).setText("new-value")

    assert login_dialog.error_label.isHidden()


def test_retry_after_error(login_dialog):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("wrong-password")

    login_dialog.show_error("Invalid credentials.")
    login_dialog.password.setText("correct-password")

    assert login_dialog.login_button.isEnabled()
    assert login_dialog.error_label.isHidden()


def test_request_login(login_dialog, qtbot):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("password")

    with qtbot.waitSignal(
        login_dialog.login_requested,
        timeout=1000
    ) as blocker:
        qtbot.mouseClick(
            login_dialog.login_button,
            Qt.MouseButton.LeftButton
        )

    assert blocker.args == ["admin", "password"]
    assert login_dialog.loading
    assert login_dialog.isVisible()


def test_reject_login(login_dialog, qtbot):
    cancel_button = login_dialog.buttons.button(
        QDialogButtonBox.StandardButton.Cancel
    )

    with qtbot.waitSignal(
        login_dialog.rejected,
        timeout=1000
    ):
        qtbot.mouseClick(
            cancel_button,
            Qt.MouseButton.LeftButton
        )

    assert login_dialog.result() == QDialog.DialogCode.Rejected


def test_disabled_login(login_dialog, qtbot):
    with qtbot.assertNotEmitted(login_dialog.login_requested):
        qtbot.mouseClick(
            login_dialog.login_button,
            Qt.MouseButton.LeftButton
        )

    assert not login_dialog.loading
    assert login_dialog.isVisible()


def test_loading_disables_controls(login_dialog):
    login_dialog.set_loading(True)

    assert login_dialog.loading
    assert not login_dialog.username.isEnabled()
    assert not login_dialog.password.isEnabled()
    assert not login_dialog.buttons.isEnabled()


def test_loading_finished_restores_controls(login_dialog):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("password")

    login_dialog.set_loading(True)
    login_dialog.set_loading(False)

    assert not login_dialog.loading
    assert login_dialog.username.isEnabled()
    assert login_dialog.password.isEnabled()
    assert login_dialog.buttons.isEnabled()
    assert login_dialog.login_button.isEnabled()


def test_reject_while_loading(login_dialog, qtbot):
    login_dialog.set_loading(True)

    with qtbot.assertNotEmitted(login_dialog.rejected):
        login_dialog.reject()

    assert login_dialog.isVisible()


def test_duplicate_login_request(login_dialog, qtbot):
    login_dialog.username.setText("admin")
    login_dialog.password.setText("password")
    login_dialog.set_loading(True)

    with qtbot.assertNotEmitted(login_dialog.login_requested):
        login_dialog.request_login()
