# Module 4 - Quản lý thực hiện kỹ thuật

Module dùng kiến trúc **PySide6 MVC + FastAPI + SQLAlchemy** và chỉ thao tác
qua REST API. Đây là module mã nguồn chờ nhóm thống nhất hợp đồng API và Database;
không tự chạy migration, không tạo database và không kết nối MySQL trực tiếp
từ client.

## Cấu trúc

- `client/`: giao diện PySide6, mô hình client, controller và API HTTP.
- `server/app/`: authentication adapter, SQLAlchemy, Pydantic, services, controllers và routers.
- `database/schema.sql`: schema MySQL 8 tạm, độc lập để chạy thử module.
- `tests/`: kiểm thử các quy tắc phân quyền và nghiệp vụ.

## Chạy server

```powershell
pip install -r server/requirements.txt
$env:DATABASE_URL="mysql+pymysql://user:password@host/database"
uvicorn server.app.main:app --reload
```

Tạo database và bảng tạm trước bằng `mysql -u root -p < database/schema.sql`,
sau đó cấu hình `DATABASE_URL`. Server không tự tạo bảng. Request cần được chạy sau
middleware xác thực chung, với `request.state.current_user` gồm `id`, `role`
và `team_id` khi cần.

## Chạy thử độc lập

Chế độ demo dùng SQLite cục bộ, dữ liệu mẫu và danh tính thử nghiệm; không cần
MySQL hoặc hệ thống đăng nhập chung. Mở hai cửa sổ CMD và chạy các lệnh sau.
Nếu chưa tạo môi trường ảo hoặc cài thư viện, làm bước chuẩn bị ở cửa sổ đầu:

```cmd
cd /d D:\module_thanhvien4
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r server\requirements.txt
```

Terminal CMD thứ nhất - chạy API:

```cmd
cd /d D:\module_thanhvien4
.venv\Scripts\activate.bat
python -m uvicorn server.standalone:app --reload
```

Terminal CMD thứ hai - chạy giao diện:

```cmd
cd /d D:\module_thanhvien4
.venv\Scripts\activate.bat
python -m client.demo
```

API demo chỉ nên chạy trên máy cá nhân tại `127.0.0.1`; không đưa lên mạng vì
chế độ này tự cấp danh tính thử nghiệm cho mọi request. Cơ sở dữ liệu được lưu
ở `technical_service_demo.sqlite3`. Dữ liệu ban đầu gồm phiếu `DEMO-WO-001`
đang chờ tiếp nhận và phiếu `DEMO-WO-002` đã gửi kết quả để trưởng kỹ thuật
thử xác nhận.

Để chạy giao diện với vai trò trưởng kỹ thuật, đặt cùng biến môi trường ở cả
hai terminal trước khi chạy lệnh:

```powershell
$env:TECHNICAL_SERVICE_DEMO_ROLE="technical_lead"
```

Giá trị mặc định là `technician`. Trong CMD, dùng `set
TECHNICAL_SERVICE_DEMO_ROLE=technical_lead` thay cho lệnh PowerShell ở trên.
Để nạp lại dữ liệu demo ban đầu, dừng server rồi xóa riêng file
`technical_service_demo.sqlite3` trước lần chạy tiếp theo.

## Chạy client nhúng

```python
from client.api import TechnicalServiceApi
from client.main import create_technical_service_window

api = TechnicalServiceApi(
    base_url="http://127.0.0.1:8000",
    auth_headers=lambda: {"Authorization": "Bearer <token-from-shared-login>"},
)
window = create_technical_service_window(api, "technician")
window.show()
```

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```
