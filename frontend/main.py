import sys

from PySide6.QtWidgets import QApplication

from frontend.Services.api_client import ApiClient
from frontend.Views.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    api = ApiClient()

    try:
        window = MainWindow(api)
        window.show()

        return app.exec()
    finally:
        api.close()


if __name__ == "__main__":
    sys.exit(main())
