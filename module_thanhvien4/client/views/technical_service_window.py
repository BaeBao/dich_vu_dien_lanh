from decimal import Decimal, InvalidOperation
from datetime import date, datetime, time
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from client.api import TechnicalServiceApi
from client.controllers import TechnicalServiceController
from client.models import ServiceHistoryItem, WorkOrderItem


class TechnicalServiceWindow(QMainWindow):
    def __init__(
        self,
        api: TechnicalServiceApi,
        actor_role: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.actor_role = actor_role
        self.controller = TechnicalServiceController(api)
        self.current_work_order_id: int | None = None
        self.controller.finished.connect(self.on_finished)
        self.controller.failed.connect(self.on_failed)

        self.setWindowTitle("Thực hiện dịch vụ kỹ thuật")
        self.resize(1180, 800)
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.build_job_tab()
        self.build_execution_tab()
        self.build_log_tab()
        self.build_material_tab()
        self.build_submit_tab()
        self.build_history_tab()
        self.controller.load_work_orders()

    def selected_id(self) -> int | None:
        row = self.jobs.currentRow()
        if row < 0:
            return None
        item = self.jobs.item(row, 0)
        return int(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def require_selection(self) -> bool:
        if self.current_work_order_id is None:
            self.notify("Hãy chọn một phiếu công việc")
            return False
        return True

    def build_job_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        filters = QHBoxLayout()
        self.job_search = QLineEdit()
        self.job_search.setPlaceholderText("Tìm mã phiếu, khách hàng hoặc thiết bị")
        self.status_filter = QComboBox()
        self.status_filter.addItem("Tất cả trạng thái", None)
        for status in (
            "ASSIGNED", "ACCEPTED", "IN_PROGRESS",
            "SUBMITTED", "REWORK_REQUIRED", "COMPLETED",
        ):
            self.status_filter.addItem(status, status)
        search_button = QPushButton("Tìm kiếm")
        search_button.clicked.connect(self.load_jobs)
        filters.addWidget(self.job_search, 1)
        filters.addWidget(self.status_filter)
        filters.addWidget(search_button)
        layout.addLayout(filters)

        self.jobs = QTableWidget(0, 6)
        self.jobs.setHorizontalHeaderLabels(
            ["Phiếu", "Khách hàng", "Thiết bị", "Loại dịch vụ", "Trạng thái", "Lịch hẹn"]
        )
        self.jobs.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.jobs.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.jobs.itemSelectionChanged.connect(self.load_selected)
        layout.addWidget(self.jobs)

        self.job_details = QPlainTextEdit()
        self.job_details.setReadOnly(True)
        self.job_details.setMaximumHeight(210)
        layout.addWidget(self.job_details)
        accept = QPushButton("Tiếp nhận công việc")
        accept.clicked.connect(self.accept_job)
        layout.addWidget(accept)
        if self.actor_role != "technician":
            accept.setVisible(False)
        self.tabs.addTab(page, "Danh sách công việc")

    def build_execution_tab(self) -> None:
        area = QScrollArea()
        page = QWidget()
        area.setWidgetResizable(True)
        area.setWidget(page)
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Cập nhật tiến độ phiếu công việc"))
        form = QFormLayout()
        self.progress_fields: dict[str, QPlainTextEdit] = {}
        labels = (
            ("equipment_condition", "Tình trạng thiết bị"),
            ("fault_cause", "Nguyên nhân hư hỏng"),
            ("inspection_result", "Kết quả kiểm tra"),
            ("repair_plan", "Phương án xử lý"),
            ("work_performed", "Công việc đã thực hiện"),
            ("issue_notes", "Vấn đề phát sinh"),
        )
        for key, label in labels:
            field = QPlainTextEdit()
            field.setMaximumHeight(70)
            self.progress_fields[key] = field
            form.addRow(label, field)
        layout.addLayout(form)
        save = QPushButton("Lưu tiến độ")
        save.clicked.connect(self.save_progress)
        layout.addWidget(save)
        if self.actor_role != "technician":
            save.setVisible(False)
            for field in self.progress_fields.values():
                field.setReadOnly(True)
        self.tabs.addTab(area, "Cập nhật quá trình")

    def build_log_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.log_content = QPlainTextEdit()
        self.log_result = QPlainTextEdit()
        self.image_before = QLineEdit()
        self.image_after = QLineEdit()
        self.log_content.setMaximumHeight(80)
        self.log_result.setMaximumHeight(60)
        form.addRow("Nội dung công việc", self.log_content)
        form.addRow("Kết quả từng bước", self.log_result)
        form.addRow("Hình trước URL", self.image_before)
        form.addRow("Hình sau URL", self.image_after)
        layout.addLayout(form)
        add = QPushButton("Thêm nhật ký kỹ thuật")
        add.clicked.connect(self.add_log)
        load = QPushButton("Tải nhật ký")
        load.clicked.connect(self.load_logs)
        layout.addWidget(add)
        layout.addWidget(load)
        self.logs_table = QTableWidget(0, 3)
        self.logs_table.setHorizontalHeaderLabels(["Thời gian", "Kỹ thuật viên", "Nội dung"])
        self.logs_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.logs_table)
        if self.actor_role != "technician":
            add.setVisible(False)
        self.tabs.addTab(page, "Nhật ký kỹ thuật")

    def build_material_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        self.material_search = QLineEdit()
        self.material_search.setPlaceholderText("Tìm vật tư")
        self.material_combo = QComboBox()
        self.quantity = QLineEdit()
        self.quantity.setPlaceholderText("Số lượng")
        load = QPushButton("Xem danh sách vật tư")
        load.clicked.connect(self.load_materials)
        add = QPushButton("Ghi nhận sử dụng")
        add.clicked.connect(self.add_material)
        row.addWidget(self.material_search)
        row.addWidget(self.material_combo, 1)
        row.addWidget(self.quantity)
        row.addWidget(load)
        row.addWidget(add)
        layout.addLayout(row)
        used_load = QPushButton("Lịch sử vật tư của phiếu")
        used_load.clicked.connect(self.load_used_materials)
        layout.addWidget(used_load)
        self.used_table = QTableWidget(0, 5)
        self.used_table.setHorizontalHeaderLabels(
            ["Vật tư", "Số lượng", "Đơn giá", "Thành tiền", "Thời gian"]
        )
        self.used_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.used_table)
        if self.actor_role != "technician":
            add.setVisible(False)
            self.quantity.setVisible(False)
        self.tabs.addTab(page, "Vật tư sử dụng")

    def build_submit_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.final_result = QPlainTextEdit()
        self.final_result.setMaximumHeight(140)
        layout.addWidget(QLabel("Kết quả cuối cùng"))
        layout.addWidget(self.final_result)
        submit = QPushButton("Gửi kết quả cho trưởng kỹ thuật")
        submit.clicked.connect(self.submit_result)
        layout.addWidget(submit)
        layout.addWidget(QLabel("Kiểm tra kết quả"))
        self.review_note = QLineEdit()
        self.review_note.setPlaceholderText("Ghi chú xác nhận hoặc yêu cầu xử lý lại")
        approve = QPushButton("Xác nhận hoàn thành")
        rework = QPushButton("Yêu cầu xử lý lại")
        approve.clicked.connect(lambda: self.review("APPROVE"))
        rework.clicked.connect(lambda: self.review("REQUEST_REWORK"))
        row = QHBoxLayout()
        row.addWidget(self.review_note, 1)
        row.addWidget(approve)
        row.addWidget(rework)
        layout.addLayout(row)
        if self.actor_role != "technician":
            submit.setVisible(False)
            self.final_result.setVisible(False)
        if self.actor_role != "technical_lead":
            self.review_note.setVisible(False)
            approve.setVisible(False)
            rework.setVisible(False)
        self.tabs.addTab(page, "Hoàn thành")

    def build_history_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.history_customer = QLineEdit()
        self.history_device = QLineEdit()
        self.history_service = QLineEdit()
        self.history_technician = QLineEdit()
        self.history_from = QLineEdit()
        self.history_to = QLineEdit()
        self.history_from.setPlaceholderText("YYYY-MM-DD hoặc ISO datetime")
        self.history_to.setPlaceholderText("YYYY-MM-DD hoặc ISO datetime")
        form.addRow("Mã khách hàng", self.history_customer)
        form.addRow("Mã thiết bị", self.history_device)
        form.addRow("Loại dịch vụ", self.history_service)
        form.addRow("Mã kỹ thuật viên", self.history_technician)
        form.addRow("Từ", self.history_from)
        form.addRow("Đến", self.history_to)
        layout.addLayout(form)
        search = QPushButton("Tra cứu lịch sử")
        search.clicked.connect(self.search_history)
        layout.addWidget(search)
        self.history_table = QTableWidget(0, 7)
        self.history_table.setHorizontalHeaderLabels(
            ["Thời gian", "Phiếu", "Khách hàng", "Thiết bị", "Loại", "Sự kiện", "Nội dung"]
        )
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.history_table)
        if self.actor_role == "technician":
            self.history_technician.setVisible(False)
        self.tabs.addTab(page, "Lịch sử dịch vụ")

    def load_jobs(self) -> None:
        self.controller.load_work_orders(
            self.status_filter.currentData(),
            self.job_search.text().strip() or None,
        )

    def load_selected(self) -> None:
        self.current_work_order_id = self.selected_id()
        if self.current_work_order_id is not None:
            self.controller.load_work_order(self.current_work_order_id)

    def accept_job(self) -> None:
        if self.require_selection():
            self.controller.accept(self.current_work_order_id)

    def save_progress(self) -> None:
        if not self.require_selection():
            return
        data = {
            key: field.toPlainText().strip()
            for key, field in self.progress_fields.items()
            if field.toPlainText().strip()
        }
        if not data:
            self.notify("Hãy nhập ít nhất một nội dung tiến độ")
        else:
            self.controller.update_progress(self.current_work_order_id, data)

    def add_log(self) -> None:
        if not self.require_selection():
            return
        content = self.log_content.toPlainText().strip()
        if not content:
            self.notify("Nội dung nhật ký không được để trống")
            return
        self.controller.create_log(
            self.current_work_order_id,
            {
                "content": content,
                "step_result": self.log_result.toPlainText().strip() or None,
                "image_before_url": self.image_before.text().strip() or None,
                "image_after_url": self.image_after.text().strip() or None,
            },
        )

    def load_logs(self) -> None:
        if self.require_selection():
            self.controller.load_logs(self.current_work_order_id)

    def load_materials(self) -> None:
        self.controller.load_materials(self.material_search.text().strip() or None)

    def add_material(self) -> None:
        if not self.require_selection():
            return
        material_id = self.material_combo.currentData()
        quantity_text = self.quantity.text().strip()
        if material_id is None or not quantity_text:
            self.notify("Chọn vật tư và nhập số lượng")
            return
        try:
            quantity = Decimal(quantity_text)
        except InvalidOperation:
            self.notify("Số lượng không hợp lệ", error=True)
            return
        if not quantity.is_finite() or quantity <= 0:
            self.notify("Số lượng phải lớn hơn 0", error=True)
            return
        self.controller.add_material(
            self.current_work_order_id, int(material_id), str(quantity)
        )

    def load_used_materials(self) -> None:
        if self.require_selection():
            self.controller.load_used_materials(self.current_work_order_id)

    def submit_result(self) -> None:
        if not self.require_selection():
            return
        result = self.final_result.toPlainText().strip()
        if not result:
            self.notify("Kết quả cuối không được để trống")
            return
        self.controller.submit(self.current_work_order_id, result)

    def review(self, action: str) -> None:
        if not self.require_selection():
            return
        note = self.review_note.text().strip()
        if not note:
            self.notify("Ghi chú kiểm tra không được để trống")
            return
        self.controller.review(self.current_work_order_id, action, note)

    def search_history(self) -> None:
        filters: dict[str, Any] = {}
        values = (
            ("customer_id", self.history_customer),
            ("device_id", self.history_device),
            ("service_type", self.history_service),
            ("technician_id", self.history_technician),
            ("from_at", self.history_from),
            ("to_at", self.history_to),
        )
        for key, field in values:
            text = field.text().strip()
            if not text:
                continue
            if key in ("customer_id", "device_id", "technician_id"):
                try:
                    number = int(text)
                except ValueError:
                    self.notify(f"{key} phải là số nguyên dương", error=True)
                    return
                if number <= 0:
                    self.notify(f"{key} phải là số nguyên dương", error=True)
                    return
                filters[key] = number
            elif key in ("from_at", "to_at"):
                try:
                    if len(text) == 10:
                        selected = date.fromisoformat(text)
                        boundary = time.max if key == "to_at" else time.min
                        text = datetime.combine(selected, boundary).isoformat()
                    else:
                        text = datetime.fromisoformat(text.replace("Z", "+00:00")).isoformat()
                except ValueError:
                    self.notify("Khoảng thời gian không đúng định dạng", error=True)
                    return
                filters[key] = text
            else:
                filters[key] = text
        self.controller.load_history(filters)

    def on_finished(self, action: str, payload: Any) -> None:
        if action == "work_orders":
            try:
                items = [WorkOrderItem.from_payload(item) for item in payload]
            except (KeyError, TypeError, ValueError) as error:
                self.notify(f"Phản hồi phiếu công việc không hợp lệ: {error}", error=True)
                return
            self.jobs.setRowCount(len(items))
            for row, item in enumerate(items):
                values = (
                    item.order_code, item.customer_name, item.device_name,
                    item.service_type, item.status, item.appointment_at or "",
                )
                for column, value in enumerate(values):
                    table_item = QTableWidgetItem(value)
                    if column == 0:
                        table_item.setData(Qt.ItemDataRole.UserRole, item.id)
                    self.jobs.setItem(row, column, table_item)
            return
        if action == "work_order":
            self.show_work_order(payload)
            return
        if action == "materials":
            self.material_combo.clear()
            for material in payload:
                label = f"{material['code']} - {material['name']} ({material['stock_quantity']} {material['unit']})"
                self.material_combo.addItem(label, material["id"])
            return
        if action == "logs":
            self.logs_table.setRowCount(len(payload))
            for row, log in enumerate(payload):
                values = (
                    str(log["created_at"]),
                    str(log["technician_id"]),
                    f"{log['content']}\n{log.get('step_result') or ''}".strip(),
                )
                for column, value in enumerate(values):
                    self.logs_table.setItem(row, column, QTableWidgetItem(value))
            return
        if action == "used_materials":
            self.used_table.setRowCount(len(payload))
            for row, usage in enumerate(payload):
                total = usage.get("total_cost")
                price = usage.get("unit_price_at_use")
                values = (
                    str(usage["material_id"]),
                    str(usage["quantity"]),
                    str(price if price is not None else "-"),
                    str(total if total is not None else "-"),
                    str(usage["used_at"]),
                )
                for column, value in enumerate(values):
                    self.used_table.setItem(row, column, QTableWidgetItem(value))
            return
        if action == "history":
            self.show_history(payload)
            return
        messages = {
            "accepted": "Đã tiếp nhận công việc",
            "progress": "Đã lưu tiến độ",
            "log_added": "Đã thêm nhật ký kỹ thuật",
            "material_added": "Đã ghi nhận vật tư sử dụng",
            "submitted": "Đã gửi kết quả để kiểm tra",
            "reviewed": "Đã ghi nhận kết quả kiểm tra",
        }
        self.notify(messages[action])
        self.load_jobs()
        if self.current_work_order_id is not None:
            self.controller.load_work_order(self.current_work_order_id)

    def show_work_order(self, payload: dict[str, Any]) -> None:
        if self.current_work_order_id != payload.get("id"):
            return
        for key, field in self.progress_fields.items():
            field.setPlainText(payload.get(key) or "")
        try:
            item = WorkOrderItem.from_payload(payload)
        except (KeyError, TypeError, ValueError) as error:
            self.notify(f"Phản hồi phiếu không hợp lệ: {error}", error=True)
            return
        assigned = ", ".join(
            str(value["technician_id"]) for value in payload.get("technicians", [])
        )
        self.job_details.setPlainText(
            "\n".join((
                f"Phiếu: {item.order_code}",
                f"Trạng thái: {item.status}",
                f"Khách hàng: {item.customer_name}",
                f"Điện thoại: {payload.get('customer_phone') or '-'}",
                f"Thiết bị: {item.device_name}",
                f"Thương hiệu / model: {payload.get('device_brand') or '-'} / {payload.get('device_model') or '-'}",
                f"Số serial: {payload.get('device_serial_number') or '-'}",
                f"Dịch vụ: {item.service_type}",
                f"Lịch hẹn: {item.appointment_at or '-'}",
                f"Địa điểm: {item.service_address}",
                f"Yêu cầu: {item.request_description}",
                f"Kỹ thuật viên phân công: {assigned or '-'}",
            ))
        )

    def show_history(self, payload: list[dict[str, Any]]) -> None:
        try:
            items = [ServiceHistoryItem.from_payload(item) for item in payload]
        except (KeyError, TypeError, ValueError) as error:
            self.notify(f"Phản hồi lịch sử không hợp lệ: {error}", error=True)
            return
        self.history_table.setRowCount(len(items))
        for row, item in enumerate(items):
            values = (
                item.occurred_at,
                str(item.work_order_id),
                str(item.customer_id),
                str(item.device_id),
                item.service_type,
                item.event_type,
                item.summary,
            )
            for column, value in enumerate(values):
                self.history_table.setItem(row, column, QTableWidgetItem(value))

    def on_failed(self, action: str, message: str) -> None:
        self.notify(f"{action}: {message}", error=True)

    def notify(self, message: str, error: bool = False) -> None:
        if error:
            QMessageBox.critical(self, "Lỗi module kỹ thuật", message)
        else:
            QMessageBox.information(self, "Module kỹ thuật", message)
