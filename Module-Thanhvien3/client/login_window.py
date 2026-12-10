from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from client.api import APIClient, APIError


class LoginWindow(QDialog):
    def __init__(self, api: APIClient, parent=None):
        super().__init__(parent)
        self.api = api
        self.user = None
        self.setWindowTitle("Dang nhap - AC Service")
        self.setFixedSize(1040, 640)
        self.setWindowModality(Qt.ApplicationModal)
        self.setStyleSheet("""
            QDialog { background: #eef3f9; }
            QLabel { color: #10243e; }
            QLineEdit { background: #ffffff; border: 1px solid #d7e1ee; border-radius: 10px; padding: 13px 14px; font-size: 15px; color: #10243e; }
            QLineEdit:focus { border: 2px solid #4f46e5; }
            QPushButton#login { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4f46e5, stop:1 #2563eb); color: white; border: none; border-radius: 10px; padding: 13px; font-size: 15px; font-weight: 700; }
            QPushButton#login:hover { background: #4338ca; }
            QPushButton#demo { background: transparent; color: #64748b; border: none; text-align:left; }
        """)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        brand = QFrame()
        brand.setObjectName("brand")
        brand.setStyleSheet("""
            QFrame#brand { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #0f172a, stop:0.55 #172554, stop:1 #1d4ed8); }
            QLabel { color: white; background: transparent; }
        """)
        brand_layout = QVBoxLayout(brand)
        brand_layout.setContentsMargins(46, 46, 46, 44)
        brand_layout.setSpacing(14)

        logo = QLabel("AC")
        logo.setFixedSize(62, 62)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("border: 2px solid rgba(255,255,255,0.65); border-radius:31px; font-size:25px; font-weight:800;")
        brand_layout.addWidget(logo)
        brand_layout.addSpacing(34)

        title = QLabel("ColdCare\nOperations")
        title.setFont(QFont("Segoe UI", 30, QFont.Bold))
        brand_layout.addWidget(title)
        subtitle = QLabel("He thong quan ly dich vu dien lanh\nTrung tam Thanh pho Da Nang")
        subtitle.setFont(QFont("Segoe UI", 13))
        subtitle.setStyleSheet("color: #cbd5e1;")
        brand_layout.addWidget(subtitle)
        brand_layout.addStretch()
        brand_layout.addWidget(QLabel("MODULE 03  /  SERVICE CONTROL"))
        brand_layout.addWidget(QLabel("Secure operations workspace"))

        form = QFrame()
        form.setStyleSheet("QFrame { background: white; }")
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(58, 62, 58, 42)

        form_layout.addWidget(QLabel("CHAO MUNG TRO LAI"))
        welcome = QLabel("Dang nhap he thong")
        welcome.setFont(QFont("Segoe UI", 25, QFont.Bold))
        form_layout.addWidget(welcome)
        form_layout.addSpacing(18)

        form_layout.addWidget(QLabel("Ten dang nhap"))
        self.username = QLineEdit("admin")
        self.username.setFixedHeight(48)
        form_layout.addWidget(self.username)
        form_layout.addSpacing(10)
        form_layout.addWidget(QLabel("Mat khau"))
        self.password = QLineEdit()
        self.password.setPlaceholderText("Nhap mat khau")
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setFixedHeight(48)
        form_layout.addWidget(self.password)
        self.password.returnPressed.connect(self.do_login)
        form_layout.addSpacing(20)

        login = QPushButton("Dang nhap")
        login.setObjectName("login")
        login.setFixedHeight(48)
        login.clicked.connect(self.do_login)
        form_layout.addWidget(login)
        form_layout.addSpacing(14)

        demo = QLabel("Tai khoan demo")
        demo.setStyleSheet("color:#94a3b8;font-size:12px")
        form_layout.addWidget(demo)
        accounts = QLabel("admin / Admin123!\ntruongkt / Truong123!\nkythuat1 / Kythuat123!")
        accounts.setStyleSheet("color:#64748b;font-size:12px;line-height:150%")
        form_layout.addWidget(accounts)
        form_layout.addStretch()

        root.addWidget(brand, 1)
        root.addWidget(form, 1)
        self.username.setFocus()

    def do_login(self):
        username = self.username.text().strip()
        password = self.password.text()
        if not username or not password:
            QMessageBox.warning(self, "Thong bao", "Vui long nhap day du tai khoan va mat khau.")
            return
        try:
            result = self.api.post("/api/v1/auth/login", json={
                "username": username,
                "password": password,
            })
            self.api.set_credentials(token=result["access_token"])
            self.user = result
            self.accept()
        except APIError as exc:
            QMessageBox.critical(self, "Dang nhap that bai", str(exc))
