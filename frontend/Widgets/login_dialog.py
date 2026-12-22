from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QDialogButtonBox,
    QLabel
)


class LoginDialog(QDialog):

    login_requested = Signal(str, str)


    def __init__(self, parent=None):
        super().__init__(parent)
        self.loading = False

        self.setWindowTitle("Login")
        self.setMinimumWidth(350)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")

        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: red;")
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        form = QFormLayout()
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        self.login_button = self.buttons.button(
            QDialogButtonBox.StandardButton.Ok
        )
        self.login_button.setText("Login")
        self.login_button.setEnabled(False)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        self.buttons.accepted.connect(self.request_login)
        self.buttons.rejected.connect(self.reject)

        self.username.textChanged.connect(
            self.validate_input
        )
        self.password.textChanged.connect(
            self.validate_input
        )

        self.username.setFocus()

    def validate_input(self) -> None:
        self.login_button.setEnabled(
            bool(self.username.text().strip())
            and bool(self.password.text())
        )
        self.error_label.hide()

    def get_credentials(self) -> tuple[str, str]:
        return (
            self.username.text().strip(),
            self.password.text()
        )

    def show_error(self, message: str) -> None:
        self.password.clear()
        self.error_label.setText(message)
        self.error_label.show()
        self.password.setFocus()


    def set_loading(self, loading: bool) -> None:
        self.loading = loading
        self.username.setEnabled(not loading)
        self.password.setEnabled(not loading)
        self.buttons.setEnabled(not loading)

        if loading:
            self.error_label.hide()
        else:
            self.validate_input()


    def reject(self) -> None:
        if not self.loading:
            super().reject()


    def request_login(self) -> None:
        if self.loading or not self.login_button.isEnabled():
            return

        username, password = self.get_credentials()

        self.set_loading(True)
        self.login_requested.emit(username, password)
