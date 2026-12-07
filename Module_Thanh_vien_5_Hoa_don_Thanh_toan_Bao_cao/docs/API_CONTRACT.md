# API Contract – Module Thành viên 5
Base path: `/api/v1/billing`

- `GET /eligible-orders`: đơn có trạng thái `COMPLETED`, đã nghiệm thu và chưa có hóa đơn.
- `POST /invoices`: `{ "service_order_id": 1, "note": "..." }`.
- `GET /invoices`: danh sách hóa đơn; có thể lọc `?status=UNPAID|PARTIAL|PAID`.
- `GET /invoices/{id}`: chi tiết hóa đơn.
- `GET /payments`: danh sách giao dịch; có thể lọc `?status=PENDING|CONFIRMED|FAILED`.
- `POST /invoices/{id}/payments`: `{ "amount": 250000, "method": "CASH|BANK_TRANSFER", "reference_no": "...", "received_by": "...", "note": "..." }`. Chuyển khoản bắt buộc `reference_no`.
- `POST /payments/{id}/confirm`: xác nhận giao dịch đã được kiểm tra.
- `POST /payments/{id}/fail?reason=...`: đánh dấu giao dịch không thành công.
- `GET /reports/summary?from_date=YYYY-MM-DD&to_date=YYYY-MM-DD`.
- `GET /reports/debts`: công nợ khách hàng tổ chức.
- `POST /reconciliations/cash`: `{ "reconciliation_date":"YYYY-MM-DD", "actual_amount":1000000, "note":"..." }`.
- `GET /reconciliations/cash`: lịch sử đối soát.

Tích hợp: không để Client tự gửi `paid_amount`, `remaining_amount`, `invoice.status` hoặc `payment.status`. Server tính lại dựa trên giao dịch đã xác nhận.
