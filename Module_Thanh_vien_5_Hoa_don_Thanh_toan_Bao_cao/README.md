# Module Thành viên 5 – Quản lý hóa đơn, thanh toán và báo cáo

Backend: FastAPI + SQLAlchemy + MySQL. Client desktop: PySide6 gọi REST API. Python 3.10+.

## Nghiệp vụ có trong module
- Lập hóa đơn từ đơn dịch vụ đã hoàn thành kỹ thuật và được khách nghiệm thu.
- Lưu các khoản nhân công, linh kiện/vật tư, chi phí khác; tổng tiền do Server tính.
- Ghi nhận thanh toán tiền mặt hoặc chuyển khoản.
- Giao dịch mới ở trạng thái `PENDING`; chỉ sau khi nhân viên kiểm tra và xác nhận mới chuyển `CONFIRMED` và được tính vào số đã thu.
- Thanh toán một phần; hóa đơn tự cập nhật `UNPAID`, `PARTIAL`, `PAID`.
- Báo cáo hóa đơn, doanh thu đã thu, số dư công nợ.
- Đối soát tiền mặt cuối ngày.
- Báo cáo công nợ khách hàng tổ chức.

## Cài đặt
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
```
Tạo database:
```sql
CREATE DATABASE dien_lanh_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Sao chép `.env.example` thành `.env`, sửa mật khẩu MySQL trong `DATABASE_URL`.

## Chạy
Mở terminal tại thư mục gốc:
```bash
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
Mở terminal thứ hai:
```bash
python client/main.py
```
API docs: http://127.0.0.1:8000/docs

## Chạy thử
1. Tab Hóa đơn → Tải đơn đủ điều kiện. Các đơn demo đủ điều kiện đã hoàn thành và nghiệm thu.
2. Chọn đơn → Lập hóa đơn.
3. Tab Thanh toán → nhập ID hóa đơn, số tiền, phương thức → Ghi nhận khoản thu.
4. Chọn giao dịch PENDING → Xác nhận giao dịch sau khi đã kiểm tra thực tế.
5. Tab Báo cáo để xem doanh thu và công nợ.
6. Tab Đối soát để nhập tiền mặt thực tế bàn giao cuối ngày.

## Tích hợp với Thành viên 1, 3, 4
`service_order_refs` chỉ là bảng adapter/demo để chạy module độc lập. Khi tích hợp:
- Dùng `Base`, `SessionLocal`, engine, auth và cấu hình từ Server trung tâm của Thành viên 1.
- Thay hàm `eligible_order()` trong `backend/app/services.py` bằng truy vấn đơn dịch vụ thực tế từ module 3/4.
- Nguồn đơn cần cung cấp: id, mã đơn, khách hàng, loại khách, trạng thái, cờ nghiệm thu, báo giá đã duyệt, chi phí nhân công, linh kiện, chi phí khác.
- Xóa `ServiceOrderRef` và phần seed demo trong `backend/app/main.py`; không tạo bảng đơn dịch vụ trùng trong CSDL dùng chung.
- Mount `router` trong FastAPI trung tâm bằng `app.include_router(router)`.
- Thêm dependency xác thực/phân quyền của Thành viên 1 vào các API ghi hóa đơn, thanh toán, xác nhận giao dịch, đối soát.
- Client đổi `API_BASE_URL` tại `client/config.py` thành IP/port Server trong mạng LAN.

## API chính
| Method | Endpoint | Chức năng |
|---|---|---|
| GET | `/api/v1/billing/eligible-orders` | Đơn đủ điều kiện lập hóa đơn |
| GET | `/api/v1/billing/invoices` | Danh sách hóa đơn |
| POST | `/api/v1/billing/invoices` | Lập hóa đơn |
| GET | `/api/v1/billing/invoices/{id}` | Chi tiết hóa đơn |
| GET | `/api/v1/billing/payments` | Danh sách giao dịch |
| POST | `/api/v1/billing/invoices/{id}/payments` | Ghi nhận khoản thu |
| POST | `/api/v1/billing/payments/{id}/confirm` | Xác nhận giao dịch |
| POST | `/api/v1/billing/payments/{id}/fail` | Đánh dấu giao dịch thất bại |
| GET | `/api/v1/billing/reports/summary` | Báo cáo doanh thu |
| GET | `/api/v1/billing/reports/debts` | Công nợ tổ chức |
| POST | `/api/v1/billing/reconciliations/cash` | Đối soát tiền mặt |
| GET | `/api/v1/billing/reconciliations/cash` | Lịch sử đối soát |

## Quy tắc an toàn nghiệp vụ
- Client không truyền số đã thu, số còn nợ hay trạng thái hóa đơn để Server tin tưởng; Server tự tính từ giao dịch `CONFIRMED`.
- Không xác nhận tự động chuyển khoản; nhân viên phải đối chiếu giao dịch trước khi bấm xác nhận.
- Không lập hóa đơn nếu đơn chưa hoàn thành/nghiệm thu hoặc đã có hóa đơn.
- Chuyển khoản cần mã tham chiếu để đối chiếu.
- Module hiện chưa tích hợp ngân hàng/QR gateway, hóa đơn điện tử hoặc đăng nhập. Những phần đó cần phối hợp Thành viên 1 và phạm vi nhóm.
