import sys

from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtGui import QFont

from client.api import APIClient
from client.login_window import LoginWindow
from client.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    api = APIClient()
    login = LoginWindow(api)
    if login.exec() != QDialog.Accepted:
        return 0
    window = MainWindow(api)
    window.set_current_user(login.user)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
