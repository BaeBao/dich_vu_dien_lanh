from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from client.api import ApiError, TechnicalServiceApi


class _Signals(QObject):
    finished = Signal(str, object)
    failed = Signal(str, str)


class _Worker(QRunnable):
    def __init__(self, action: str, operation: Callable[[], Any]) -> None:
        super().__init__()
        self.action = action
        self.operation = operation
        self.signals = _Signals()

    def run(self) -> None:
        try:
            result = self.operation()
        except ApiError as error:
            self.signals.failed.emit(self.action, str(error))
        except Exception as error:
            self.signals.failed.emit(self.action, f"Lỗi không mong muốn: {error}")
        else:
            self.signals.finished.emit(self.action, result)


class TechnicalServiceController(QObject):
    finished = Signal(str, object)
    failed = Signal(str, str)

    def __init__(self, api: TechnicalServiceApi) -> None:
        super().__init__()
        self.api = api
        self.pool = QThreadPool.globalInstance()

    def run(self, action: str, operation: Callable[[], Any]) -> None:
        worker = _Worker(action, operation)
        worker.signals.finished.connect(self.finished)
        worker.signals.failed.connect(self.failed)
        self.pool.start(worker)

    def load_work_orders(self, status: str | None = None, search: str | None = None) -> None:
        self.run("work_orders", lambda: self.api.get_work_orders(status, search))

    def load_work_order(self, work_order_id: int) -> None:
        self.run("work_order", lambda: self.api.get_work_order(work_order_id))

    def accept(self, work_order_id: int) -> None:
        self.run("accepted", lambda: self.api.accept_work_order(work_order_id))

    def update_progress(self, work_order_id: int, data: dict[str, Any]) -> None:
        self.run("progress", lambda: self.api.update_progress(work_order_id, data))

    def load_logs(self, work_order_id: int) -> None:
        self.run("logs", lambda: self.api.get_logs(work_order_id))

    def create_log(self, work_order_id: int, data: dict[str, Any]) -> None:
        self.run("log_added", lambda: self.api.create_log(work_order_id, data))

    def load_materials(self, search: str | None = None) -> None:
        self.run("materials", lambda: self.api.get_materials(search))

    def load_used_materials(self, work_order_id: int) -> None:
        self.run("used_materials", lambda: self.api.get_work_order_materials(work_order_id))

    def add_material(self, work_order_id: int, material_id: int, quantity: str) -> None:
        self.run(
            "material_added",
            lambda: self.api.add_material(work_order_id, material_id, quantity),
        )

    def submit(self, work_order_id: int, final_result: str) -> None:
        self.run("submitted", lambda: self.api.submit_result(work_order_id, final_result))

    def review(self, work_order_id: int, action: str, note: str) -> None:
        self.run("reviewed", lambda: self.api.review_result(work_order_id, action, note))

    def load_history(self, filters: dict[str, Any]) -> None:
        self.run("history", lambda: self.api.get_history(filters))
