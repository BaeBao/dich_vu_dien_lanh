
import os
from pathlib import Path
from dotenv import load_dotenv

# Xác định thư mục gốc của project
BASE_DIR = Path(__file__).resolve().parents[2]

# Đọc file .env tại thư mục gốc
ENV_FILE = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

# Lấy thông tin kết nối database
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        f"Không tìm thấy DATABASE_URL trong file {ENV_FILE}"
    )

API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))
