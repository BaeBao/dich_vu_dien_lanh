# Database MySQL tạm cho Module 4

`schema.sql` là schema độc lập để chạy và kiểm thử module khi chưa tích hợp
với các thành viên khác. Script tạo database `member4_technical_service` và
các bảng nghiệp vụ được module sử dụng.

Chạy bằng MySQL 8:

```powershell
cmd.exe /c "mysql -u root -p < database\schema.sql"
cmd.exe /c "mysql -u root -p member4_technical_service < database\seed.sql"
```

`seed.sql` thêm khách hàng, thiết bị, phiếu việc, phân công, nhật ký, vật tư
và lịch sử **giả lập** để thử chức năng. Chỉ chạy một lần trên database tạm
trống; không dùng các bản ghi mẫu này làm dữ liệu khách hàng thật.

## Kết nối và xem dữ liệu

Kiểm tra MySQL đang chạy, sau đó mở PowerShell tại thư mục dự án. Thay `root`
bằng tài khoản MySQL của bạn nếu cần:

```powershell
mysql -u root -p
```

Nhập mật khẩu MySQL (ký tự sẽ không hiện), rồi chạy:

```sql
USE member4_technical_service;
SHOW TABLES;
SELECT * FROM work_orders;
SELECT * FROM work_order_technicians;
SELECT * FROM work_logs;
SELECT * FROM materials;
SELECT * FROM work_order_materials;
SELECT * FROM service_history ORDER BY occurred_at DESC;
```

Thoát MySQL bằng `exit`. Có thể chạy truy vấn trực tiếp từ PowerShell mà không
vào dấu nhắc MySQL:

```powershell
mysql -u root -p member4_technical_service -e "SELECT order_code, customer_name, device_name, status FROM work_orders;"
```

Trong MySQL Workbench, kết nối đến `127.0.0.1:3306`, mở `database/schema.sql`
và chạy script trước; tiếp đó mở và chạy `database/seed.sql`. Làm mới mục
**Schemas** để thấy database và các bảng.

Sau đó cấu hình server:

```powershell
$env:DATABASE_URL="mysql+pymysql://user:password@127.0.0.1:3306/member4_technical_service"
uvicorn server.app.main:app --reload
```

Đổi `user:password` thành tài khoản MySQL thật. Nếu mật khẩu có ký tự đặc biệt
như `@`, `:`, `/` hoặc `#`, cần URL-encode phần mật khẩu trong `DATABASE_URL`.
Server không tự tạo bảng; script schema phải chạy trước.

Script không xóa dữ liệu hiện có và dùng `CREATE TABLE IF NOT EXISTS`. Các
`customer_id`, `device_id`, `actor_id`, `technician_id` và `technical_team_id`
chưa có foreign key vì các bảng khách hàng, thiết bị, người dùng và nhóm thuộc
các module khác chưa được tích hợp. `work_order_technicians` là bảng hỗ trợ
phân công nhiều kỹ thuật viên cho một phiếu.

Đây là schema tạm của module, không áp dụng trực tiếp lên database chung.
Trước khi tích hợp, nhóm cần đối chiếu tên bảng/cột, khoá ngoại, bảng phân công
và migration với hợp đồng Database tổng thể.
