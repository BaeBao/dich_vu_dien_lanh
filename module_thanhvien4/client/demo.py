import os
import sys

from PySide6.QtWidgets import QApplication

from client.api import TechnicalServiceApi
from client.main import create_technical_service_window


def main() -> int:
    actor_role = os.getenv("TECHNICAL_SERVICE_DEMO_ROLE", "technician").strip()
    if actor_role not in {"technician", "technical_lead"}:
        raise ValueError(
            "TECHNICAL_SERVICE_DEMO_ROLE phải là technician hoặc technical_lead"
        )

    app = QApplication(sys.argv)
    api = TechnicalServiceApi(
        base_url="http://127.0.0.1:8000",
        auth_headers=lambda: {},
    )
    window = create_technical_service_window(api, actor_role)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
