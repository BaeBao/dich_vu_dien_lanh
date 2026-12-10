import os

import requests
from dotenv import load_dotenv

load_dotenv()


class APIError(Exception):
    pass


class APIClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, token: str | None = None):
        self.base_url = (base_url or os.getenv("CLIENT_API_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.api_key = api_key or os.getenv("CLIENT_API_KEY")
        self.token = token
        self.session = requests.Session()
        self._refresh_headers()

    def set_credentials(self, api_key: str = "", token: str = "") -> None:
        self.api_key = api_key or None
        self.token = token or None
        self._refresh_headers()

    def _refresh_headers(self) -> None:
        self.session.headers.clear()
        self.session.headers["Accept"] = "application/json"
        self.session.headers["Content-Type"] = "application/json"
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"
        elif self.api_key:
            self.session.headers["X-API-Key"] = self.api_key

    def request(self, method: str, path: str, **kwargs):
        try:
            response = self.session.request(method, f"{self.base_url}{path}", timeout=10, **kwargs)
        except requests.RequestException as exc:
            raise APIError(f"Khong the ket noi server: {exc}") from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise APIError(str(detail))
        if response.status_code == 204:
            return None
        return response.json()

    def get(self, path: str, params=None):
        return self.request("GET", path, params=params)

    def post(self, path: str, json=None):
        return self.request("POST", path, json=json)

    def patch(self, path: str, json=None):
        return self.request("PATCH", path, json=json)

    def delete(self, path: str):
        return self.request("DELETE", path)
