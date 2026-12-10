from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QInputDialog, QMainWindow, QMessageBox,
    QPushButton, QSpinBox, QTabWidget, QTextEdit, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QFrame, QGraphicsDropShadowEffect, QGridLayout,
)

from client.api import APIClient, APIError
from client.login_window import LoginWindow


def set_table(table: QTableWidget, columns: list[str], rows: list[list[str]]) -> None:
    table.setColumnCount(len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for column_index, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(row_index, column_index, item)
    table.resizeColumnsToContents()
    table.setAlternatingRowColors(True)
    table.verticalHeader().setDefaultSectionSize(38)
    table.setShowGrid(False)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    table.horizontalHeader().setStretchLastSection(True)


class CredentialsDialog(QDialog):
    def __init__(self, username: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Dang nhap he thong")
        self.setFixedWidth(390)
        layout = QFormLayout(self)
        layout.setSpacing(12)
        self.username = QLineEdit(username)
        self.username.setPlaceholderText("Ten dang nhap")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Mat khau")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Tai khoan:", self.username)
        layout.addRow("Mat khau:", self.password)
        layout.addRow(QLabel("Tai khoan demo: admin / Admin123!"))
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class RequestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tiep nhan yeu cau moi")
        layout = QFormLayout(self)
        self.customer = QSpinBox(); self.customer.setRange(1, 999999999)
        self.location = QSpinBox(); self.location.setRange(1, 999999999)
        self.device = QSpinBox(); self.device.setRange(0, 999999999)
        self.service = QSpinBox(); self.service.setRange(1, 999999999)
        self.request_type = QComboBox()
        self.request_type.addItems(["installation", "maintenance", "warranty", "repair", "package"])
        self.priority = QComboBox()
        self.priority.addItems(["low", "normal", "high", "urgent"])
        self.description = QTextEdit()
        layout.addRow("Khach hang ID:", self.customer)
        layout.addRow("Dia diem ID:", self.location)
        layout.addRow("Thiet bi ID (0 neu chua co):", self.device)
        layout.addRow("Dich vu ID:", self.service)
        layout.addRow("Loai yeu cau:", self.request_type)
        layout.addRow("Do uu tien:", self.priority)
        layout.addRow("Mo ta:", self.description)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def payload(self) -> dict:
        return {
            "customer_id": self.customer.value(),
            "location_id": self.location.value(),
            "device_id": self.device.value() or None,
            "service_id": self.service.value(),
            "request_type": self.request_type.currentText(),
            "priority": self.priority.currentText(),
            "description": self.description.toPlainText().strip() or None,
        }


class AppointmentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lap lich hen")
        layout = QFormLayout(self)
        self.request_id = QSpinBox(); self.request_id.setRange(1, 999999999)
        self.appointment_date = QLineEdit(date.today().isoformat())
        self.start_time = QLineEdit("08:00")
        self.end_time = QLineEdit("09:00")
        self.note = QTextEdit()
        layout.addRow("Yeu cau ID:", self.request_id)
        layout.addRow("Ngay (YYYY-MM-DD):", self.appointment_date)
        layout.addRow("Bat dau:", self.start_time)
        layout.addRow("Ket thuc:", self.end_time)
        layout.addRow("Ghi chu:", self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    def __init__(self, api: APIClient):
        super().__init__()
        self.api = api
        self.setWindowTitle("ColdCare Operations | Module 3")
        self.resize(1380, 820)
        self.current_user = None
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f4f7fb; color: #172033; font-family: "Segoe UI"; font-size: 13px; }
            QTabWidget::pane { border: 1px solid #e3eaf3; border-radius: 14px; background: white; top: -1px; }
            QTabBar::tab { background: #edf2f8; color: #64748b; padding: 12px 22px; margin-right: 5px; border-radius: 10px; }
            QTabBar::tab:selected { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4f46e5, stop:1 #2563eb); color: white; font-weight: 700; }
            QPushButton { background: #2563eb; color: white; border: none; border-radius: 9px; padding: 9px 14px; font-weight: 700; }
            QPushButton:hover { background: #1d4ed8; }
            QPushButton:pressed { background: #1e40af; }
            QLineEdit, QComboBox, QSpinBox, QTextEdit { background: white; border: 1px solid #d8e2ef; border-radius: 8px; padding: 7px; }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus { border: 2px solid #4f46e5; }
            QTableWidget { background: white; alternate-background-color: #f8fafc; gridline-color: transparent; border: none; border-radius: 12px; outline: none; }
            QTableWidget::item { padding: 8px 6px; border-bottom: 1px solid #eef2f7; }
            QTableWidget::item:selected { background: #e8efff; color: #1e3a8a; }
            QHeaderView::section { background: #f1f5fb; color: #64748b; border: none; border-right: 1px solid #e5ebf3; padding: 10px 8px; font-weight: 700; }
            QLabel { color: #334155; }
            QDialog { background: #f8fafc; }
        """)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(14)

        top = QHBoxLayout()
        brand = QLabel("COLDCARE")
        brand.setStyleSheet("color:#4f46e5;font-size:22px;font-weight:800;letter-spacing:1px")
        top.addWidget(brand)
        top.addSpacing(14)
        subtitle = QLabel("SERVICE OPERATIONS")
        subtitle.setStyleSheet("color:#94a3b8;font-size:11px;font-weight:700")
        top.addWidget(subtitle)
        top.addStretch()
        refresh = QPushButton("  Lam moi  ")
        refresh.clicked.connect(self.refresh_all)
        credentials = QPushButton("Dang xuat")
        credentials.clicked.connect(self.change_credentials)
        top.addWidget(refresh)
        top.addWidget(credentials)
        top.addStretch()
        self.user_label = QLabel("Chua dang nhap")
        self.user_label.setStyleSheet("background:#ffffff;color:#1d4ed8;border:1px solid #dfe7f2;border-radius:10px;padding:9px 14px;font-weight:700")
        top.addWidget(self.user_label)
        outer.addLayout(top)

        cards = QGridLayout()
        cards.setSpacing(10)
        self.summary_cards = []
        for index, (title, accent) in enumerate([
            ("Tong yeu cau", "#4f46e5"),
            ("Cho xu ly", "#f59e0b"),
            ("Da phan cong", "#0ea5e9"),
            ("Lich hen", "#8b5cf6"),
            ("KTV san sang", "#10b981"),
            ("Phan cong mo", "#ef4444"),
        ]):
            card = QFrame()
            card.setStyleSheet("QFrame { background:white;border:1px solid #e3eaf3;border-radius:12px; }")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            value = QLabel("0")
            value.setStyleSheet(f"color:{accent};font-size:26px;font-weight:800")
            label = QLabel(title)
            label.setStyleSheet("color:#64748b;font-size:11px;font-weight:700")
            card_layout.addWidget(value)
            card_layout.addWidget(label)
            cards.addWidget(card, 0, index)
            self.summary_cards.append(value)
        outer.addLayout(cards)

        self.tabs = QTabWidget()
        outer.addWidget(self.tabs)
        self._build_requests_tab()
        self._build_appointments_tab()
        self._build_technicians_tab()
        self._build_assignments_tab()
        self.refresh_all()

    def set_current_user(self, user: dict) -> None:
        self.current_user = user
        self.user_label.setText(f"{user['full_name']}  •  {user['role'].upper()}")

    def notify_error(self, exc: Exception) -> None:
        QMessageBox.warning(self, "Loi", str(exc))

    def change_credentials(self) -> None:
        self.api.set_credentials(api_key="", token="")
        self.current_user = None
        dialog = LoginWindow(self.api, parent=self)
        if dialog.exec() == QDialog.Accepted:
            self.current_user = dialog.user
            self.user_label.setText(f"{dialog.user['full_name']}  •  {dialog.user['role'].upper()}")
            self.refresh_all()
        else:
            self.close()

    def refresh_all(self) -> None:
        try:
            self.load_summary()
            self.load_requests()
            self.load_appointments()
            self.load_technicians()
            self.load_assignments()
        except APIError as exc:
            self.notify_error(exc)

    def _build_requests_tab(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        toolbar = QHBoxLayout()
        self.request_status = QComboBox()
        self.request_status.addItem("Tat ca", "")
        for value in ["pending", "confirmed", "assigned", "accepted", "in_progress", "technically_completed", "cancelled"]:
            self.request_status.addItem(value, value)
        self.request_status.currentIndexChanged.connect(self.load_requests)
        create = QPushButton("Tiep nhan moi")
        create.clicked.connect(self.create_request)
        confirm = QPushButton("Xac nhan")
        confirm.clicked.connect(self.confirm_request)
        cancel = QPushButton("Huy")
        cancel.clicked.connect(self.cancel_request)
        delete = QPushButton("Xoa")
        delete.clicked.connect(self.delete_request)
        toolbar.addWidget(QLabel("Trang thai:"))
        toolbar.addWidget(self.request_status)
        toolbar.addWidget(create); toolbar.addWidget(confirm); toolbar.addWidget(cancel); toolbar.addWidget(delete)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        self.request_table = QTableWidget()
        self.request_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.request_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.request_table)
        self.summary_label = QLabel()
        layout.addWidget(self.summary_label)
        self.tabs.addTab(widget, "Yeu cau dich vu")

    def load_summary(self) -> None:
        data = self.api.get("/api/v1/dashboard/summary")
        requests_data = data["requests"]
        values = [
            requests_data["total"],
            requests_data["pending"],
            requests_data["assigned"],
            data["appointments"],
            data["technicians"],
            data["active_assignments"],
        ]
        for value_label, value in zip(self.summary_cards, values):
            value_label.setText(str(value))
        self.summary_label.setText(
            f"Tong yeu cau: {requests_data['total']} | Cho xu ly: {requests_data['pending']} | "
            f"Da phan cong: {requests_data['assigned']} | Lich hen sap toi: {data['appointments']} | "
            f"Ky thuat vien san sang: {data['technicians']} | Phan cong dang mo: {data['active_assignments']}"
        )

    def load_requests(self) -> None:
        status = self.request_status.currentData()
        params = {"status": status} if status else None
        data = self.api.get("/api/v1/requests", params=params)
        rows = [[
            str(x["id"]), str(x["customer_id"]), str(x["location_id"]), str(x["device_id"] or ""),
            str(x["service_id"]), x["request_type"], x["priority"], x["status"],
            x["description"] or "", x["created_at"],
        ] for x in data]
        set_table(self.request_table, ["ID", "Khach", "Dia diem", "Thiet bi", "Dich vu", "Loai", "UU tien", "Trang thai", "Mo ta", "Ngay tao"], rows)

    def selected_request_id(self) -> int | None:
        row = self.request_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Thong bao", "Hay chon mot yeu cau.")
            return None
        return int(self.request_table.item(row, 0).text())

    def create_request(self) -> None:
        dialog = RequestDialog(self)
        if dialog.exec():
            try:
                self.api.post("/api/v1/requests", json=dialog.payload())
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def confirm_request(self) -> None:
        request_id = self.selected_request_id()
        if request_id:
            try:
                self.api.post(f"/api/v1/requests/{request_id}/confirm")
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def cancel_request(self) -> None:
        request_id = self.selected_request_id()
        if request_id:
            reason, ok = QInputDialog.getText(self, "Huy yeu cau", "Ly do:", echo=QLineEdit.EchoMode.Normal)
            if ok:
                try:
                    self.api.post(f"/api/v1/requests/{request_id}/cancel", json={"reason": reason})
                    self.refresh_all()
                except APIError as exc:
                    self.notify_error(exc)

    def delete_request(self) -> None:
        request_id = self.selected_request_id()
        if request_id and QMessageBox.question(self, "Xac nhan", "Xoa yeu cau da chon?") == QMessageBox.StandardButton.Yes:
            try:
                self.api.delete(f"/api/v1/requests/{request_id}")
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def _build_appointments_tab(self) -> None:
        widget = QWidget(); layout = QVBoxLayout(widget)
        toolbar = QHBoxLayout()
        create = QPushButton("Lap lich hen"); create.clicked.connect(self.create_appointment)
        refresh = QPushButton("Tai lich"); refresh.clicked.connect(self.load_appointments)
        toolbar.addWidget(create); toolbar.addWidget(refresh); toolbar.addStretch()
        layout.addLayout(toolbar)
        self.appointment_table = QTableWidget()
        layout.addWidget(self.appointment_table)
        self.tabs.addTab(widget, "Lich hen")

    def create_appointment(self) -> None:
        dialog = AppointmentDialog(self)
        if dialog.exec():
            payload = {
                "request_id": dialog.request_id.value(),
                "appointment_date": dialog.appointment_date.text().strip(),
                "start_time": dialog.start_time.text().strip(),
                "end_time": dialog.end_time.text().strip() or None,
                "note": dialog.note.toPlainText().strip() or None,
            }
            try:
                self.api.post("/api/v1/appointments", json=payload)
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def load_appointments(self) -> None:
        data = self.api.get("/api/v1/appointments")
        rows = [[str(x["id"]), str(x["request_id"]), x["appointment_date"], x["start_time"], x["end_time"] or "", x["status"], x["note"] or ""] for x in data]
        set_table(self.appointment_table, ["ID", "Yeu cau", "Ngay", "Bat dau", "Ket thuc", "Trang thai", "Ghi chu"], rows)

    def _build_technicians_tab(self) -> None:
        widget = QWidget(); layout = QVBoxLayout(widget)
        toolbar = QHBoxLayout()
        refresh = QPushButton("Tai danh sach"); refresh.clicked.connect(self.load_technicians)
        toolbar.addWidget(refresh); toolbar.addStretch()
        layout.addLayout(toolbar)
        self.technician_table = QTableWidget()
        layout.addWidget(self.technician_table)
        self.tabs.addTab(widget, "Ky thuat vien")

    def load_technicians(self) -> None:
        data = self.api.get("/api/v1/technicians")
        rows = [[str(x["id"]), str(x["user_id"]), x["employee_code"], x["full_name"], x["phone"] or "", x["skill"] or "", "Co" if x["is_active"] else "Khong"] for x in data]
        set_table(self.technician_table, ["ID", "User ID", "Ma NV", "Ho ten", "Dien thoai", "Ky nang", "Hoat dong"], rows)

    def _build_assignments_tab(self) -> None:
        widget = QWidget(); layout = QVBoxLayout(widget)
        toolbar = QHBoxLayout()
        self.assignment_request = QSpinBox(); self.assignment_request.setRange(0, 999999999)
        self.assignment_technician = QSpinBox(); self.assignment_technician.setRange(0, 999999999)
        assign = QPushButton("Phan cong")
        accept = QPushButton("Nhan viec")
        reassign = QPushButton("Dieu chuyen")
        history = QPushButton("Lich su")
        refresh = QPushButton("Lam moi")
        assign.clicked.connect(self.assign_request)
        accept.clicked.connect(self.accept_assignment)
        reassign.clicked.connect(self.reassign_assignment)
        history.clicked.connect(self.show_history)
        refresh.clicked.connect(self.load_assignments)
        toolbar.addWidget(QLabel("Yeu cau:")); toolbar.addWidget(self.assignment_request)
        toolbar.addWidget(QLabel("KTV ID:")); toolbar.addWidget(self.assignment_technician)
        toolbar.addWidget(assign); toolbar.addWidget(accept); toolbar.addWidget(reassign); toolbar.addWidget(history); toolbar.addWidget(refresh)
        layout.addLayout(toolbar)
        self.assignment_table = QTableWidget()
        layout.addWidget(self.assignment_table)
        self.tabs.addTab(widget, "Phan cong ky thuat")

    def selected_assignment_id(self) -> int | None:
        row = self.assignment_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Thong bao", "Hay chon mot phan cong.")
            return None
        return int(self.assignment_table.item(row, 0).text())

    def load_assignments(self) -> None:
        data = self.api.get("/api/v1/assignments")
        rows = [[
            str(x["id"]), str(x["request_id"]), str(x["technician_id"]),
            x["technician"]["full_name"] if x.get("technician") else "",
            x["assignment_status"], x["assigned_at"], x["accepted_at"] or "", x["note"] or "",
        ] for x in data]
        set_table(self.assignment_table, ["ID", "Yeu cau", "KTV", "Ho ten", "Trang thai", "Ngay giao", "Ngay nhan", "Ghi chu"], rows)

    def assign_request(self) -> None:
        request_id = self.assignment_request.value()
        technician_id = self.assignment_technician.value()
        if not request_id or not technician_id:
            QMessageBox.information(self, "Thong bao", "Nhap Yeu cau ID va Ky thuat vien ID.")
            return
        try:
            self.api.post("/api/v1/assignments", json={"request_id": request_id, "technician_id": technician_id})
            self.refresh_all()
        except APIError as exc:
            self.notify_error(exc)

    def accept_assignment(self) -> None:
        assignment_id = self.selected_assignment_id()
        if assignment_id:
            try:
                self.api.post(f"/api/v1/assignments/{assignment_id}/accept")
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def reassign_assignment(self) -> None:
        assignment_id = self.selected_assignment_id()
        technician_id = self.assignment_technician.value()
        if assignment_id and technician_id:
            try:
                self.api.post(f"/api/v1/assignments/{assignment_id}/reassign", json={"technician_id": technician_id})
                self.refresh_all()
            except APIError as exc:
                self.notify_error(exc)

    def show_history(self) -> None:
        request_id = self.assignment_request.value()
        if not request_id:
            QMessageBox.information(self, "Thong bao", "Nhap Yeu cau ID.")
            return
        try:
            data = self.api.get(f"/api/v1/assignments/history/{request_id}")
            lines = [f"{x['created_at']} | {x['action']} | KTV {x['technician_id']} | {x['note'] or ''}" for x in data]
            QMessageBox.information(self, "Lich su phan cong", "\n".join(lines) if lines else "Chua co lich su.")
        except APIError as exc:
            self.notify_error(exc)
