from typing import Any, Callable, Mapping, Optional
from urllib.parse import urljoin

import requests


class ApiError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class TechnicalServiceApi:
    def __init__(
        self,
        base_url: str,
        auth_headers: Callable[[], Mapping[str, str]],
        timeout: float = 15,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.auth_headers = auth_headers
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json: Optional[dict[str, Any]] = None,
    ) -> Any:
        try:
            response = requests.request(
                method,
                urljoin(self.base_url, path.lstrip("/")),
                params=params,
                json=json,
                headers={
                    **dict(self.auth_headers()),
                    "Accept": "application/json",
                },
                timeout=self.timeout,
            )
        except requests.RequestException as error:
            raise ApiError("Không thể kết nối máy chủ dịch vụ") from error
        if not response.ok:
            try:
                body = response.json()
            except ValueError:
                body = {}
            detail = body.get("detail") if isinstance(body, dict) else None
            raise ApiError(str(detail or response.reason), response.status_code)
        if response.status_code == 204:
            return None
        try:
            return response.json()
        except ValueError as error:
            raise ApiError("Máy chủ trả về dữ liệu JSON không hợp lệ", response.status_code) from error

    def get_work_orders(self, status=None, search=None):
        return self.request("GET", "/api/v1/technical/work-orders", params={"status": status, "search": search})

    def get_work_order(self, work_order_id: int):
        return self.request("GET", f"/api/v1/technical/work-orders/{work_order_id}")

    def accept_work_order(self, work_order_id: int):
        return self.request("POST", f"/api/v1/technical/work-orders/{work_order_id}/accept")

    def update_progress(self, work_order_id: int, data: dict[str, Any]):
        return self.request("PATCH", f"/api/v1/technical/work-orders/{work_order_id}/progress", json=data)

    def get_logs(self, work_order_id: int):
        return self.request("GET", f"/api/v1/technical/work-orders/{work_order_id}/logs")

    def create_log(self, work_order_id: int, data: dict[str, Any]):
        return self.request("POST", f"/api/v1/technical/work-orders/{work_order_id}/logs", json=data)

    def get_materials(self, search=None):
        return self.request("GET", "/api/v1/technical/materials", params={"search": search})

    def get_work_order_materials(self, work_order_id: int):
        return self.request("GET", f"/api/v1/technical/work-orders/{work_order_id}/materials")

    def add_material(self, work_order_id: int, material_id: int, quantity: str):
        return self.request(
            "POST",
            f"/api/v1/technical/work-orders/{work_order_id}/materials",
            json={"material_id": material_id, "quantity": quantity},
        )

    def submit_result(self, work_order_id: int, final_result: str):
        return self.request(
            "POST",
            f"/api/v1/technical/work-orders/{work_order_id}/submit",
            json={"final_result": final_result},
        )

    def review_result(self, work_order_id: int, action: str, note: str):
        return self.request(
            "POST",
            f"/api/v1/technical/work-orders/{work_order_id}/review",
            json={"action": action, "note": note},
        )

    def get_history(self, filters: dict[str, Any]):
        return self.request("GET", "/api/v1/technical/history", params=filters)
