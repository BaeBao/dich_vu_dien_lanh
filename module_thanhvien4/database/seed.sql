-- SAMPLE DATA ONLY. Run once after schema.sql on the temporary development DB.
USE member4_technical_service;

START TRANSACTION;

INSERT INTO materials
    (code, name, unit, stock_quantity, unit_price, is_active)
VALUES
    ('DEMO-CAP-35', 'Tụ điện máy lạnh 35uF (mẫu)', 'cái', 7.500, 85000.00, TRUE),
    ('DEMO-FILTER', 'Lưới lọc máy lạnh (mẫu)', 'cái', 12.000, 45000.00, TRUE);

INSERT INTO work_orders
    (order_code, technical_team_id, customer_id, customer_name, customer_phone,
     device_id, device_name, device_brand, device_model, device_serial_number,
     service_type, request_description, service_address, appointment_at, status,
     equipment_condition, fault_cause, inspection_result, repair_plan,
     work_performed, final_result, issue_notes, started_at, completed_at)
VALUES
    ('WO-DEMO-001', 7, 1001, 'Nguyễn Minh An (mẫu)', '0905000001',
     2001, 'Máy lạnh treo tường 1.5HP', 'Daikin', 'FTKY35', 'DEMO-AC-001',
     'REPAIR', 'Máy chạy nhưng không làm lạnh', 'Hải Châu, Đà Nẵng (mẫu)',
     NOW(6) - INTERVAL 1 HOUR, 'IN_PROGRESS',
     'Máy hoạt động, gió yếu', 'Nghi tụ điện suy giảm',
     'Đã kiểm tra tụ và đo thông số', 'Thay tụ điện đúng thông số',
     'Đã tháo kiểm tra và chuẩn bị thay tụ', NULL, 'Chờ chạy thử sau thay thế',
     NOW(6) - INTERVAL 30 MINUTE, NULL),
    ('WO-DEMO-002', 7, 1002, 'Trần Thu Hà (mẫu)', '0905000002',
     2002, 'Máy lạnh âm trần', 'Panasonic', 'S-3448PF3H', 'DEMO-AC-002',
     'MAINTENANCE', 'Bảo dưỡng định kỳ', 'Thanh Khê, Đà Nẵng (mẫu)',
     NOW(6) - INTERVAL 1 DAY, 'COMPLETED',
     'Máy hoạt động bình thường, dàn lạnh bám bụi', NULL,
     'Đã kiểm tra dàn lạnh và thoát nước', 'Vệ sinh dàn lạnh, kiểm tra vận hành',
     'Đã vệ sinh và chạy thử thiết bị', 'Máy vận hành ổn định sau bảo dưỡng',
     NULL, NOW(6) - INTERVAL 25 HOUR, NOW(6) - INTERVAL 24 HOUR),
    ('WO-DEMO-003', 7, 1003, 'Lê Quốc Bảo (mẫu)', '0905000003',
     2003, 'Máy lạnh inverter', 'Toshiba', 'RAS-H13', 'DEMO-AC-003',
     'REPAIR', 'Máy phát tiếng ồn khi hoạt động', 'Sơn Trà, Đà Nẵng (mẫu)',
     NOW(6) + INTERVAL 2 HOUR, 'ASSIGNED',
     NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL);

INSERT INTO work_order_technicians (work_order_id, technician_id)
SELECT id, 101 FROM work_orders WHERE order_code = 'WO-DEMO-001';

INSERT INTO work_order_technicians (work_order_id, technician_id)
SELECT id, 101 FROM work_orders WHERE order_code = 'WO-DEMO-002';

INSERT INTO work_order_technicians (work_order_id, technician_id)
SELECT id, 102 FROM work_orders WHERE order_code = 'WO-DEMO-002';

INSERT INTO work_order_technicians (work_order_id, technician_id)
SELECT id, 102 FROM work_orders WHERE order_code = 'WO-DEMO-003';

INSERT INTO work_logs
    (work_order_id, technician_id, content, step_result, created_at)
SELECT id, 101, 'Kiểm tra tình trạng thiết bị (dữ liệu mẫu)',
       'Xác định tụ điện có dấu hiệu suy giảm',
       NOW(6) - INTERVAL 20 MINUTE
FROM work_orders WHERE order_code = 'WO-DEMO-001';

INSERT INTO work_logs
    (work_order_id, technician_id, content, step_result, created_at)
SELECT id, 101, 'Vệ sinh và kiểm tra vận hành (dữ liệu mẫu)',
       'Thiết bị hoạt động ổn định sau bảo dưỡng',
       NOW(6) - INTERVAL 24 HOUR
FROM work_orders WHERE order_code = 'WO-DEMO-002';

INSERT INTO work_order_materials
    (work_order_id, material_id, technician_id, quantity, unit_price_at_use, used_at)
SELECT wo.id, m.id, 101, 1.000, 85000.00, NOW(6) - INTERVAL 24 HOUR
FROM work_orders AS wo
JOIN materials AS m ON m.code = 'DEMO-CAP-35'
WHERE wo.order_code = 'WO-DEMO-002';

INSERT INTO service_history
    (work_order_id, customer_id, device_id, service_type, actor_id, technician_id,
     event_type, previous_status, new_status, summary, occurred_at)
SELECT id, customer_id, device_id, service_type, 101, 101,
       'WORK_ACCEPTED', 'ASSIGNED', 'ACCEPTED',
       'Kỹ thuật viên đã tiếp nhận phiếu (dữ liệu mẫu)',
       NOW(6) - INTERVAL 30 MINUTE
FROM work_orders WHERE order_code = 'WO-DEMO-001';

INSERT INTO service_history
    (work_order_id, customer_id, device_id, service_type, actor_id, technician_id,
     event_type, previous_status, new_status, summary, occurred_at)
SELECT id, customer_id, device_id, service_type, 101, 101,
       'PROGRESS_UPDATED', 'ACCEPTED', 'IN_PROGRESS',
       'Đã ghi nhận kiểm tra tụ điện (dữ liệu mẫu)',
       NOW(6) - INTERVAL 20 MINUTE
FROM work_orders WHERE order_code = 'WO-DEMO-001';

INSERT INTO service_history
    (work_order_id, customer_id, device_id, service_type, actor_id, technician_id,
     event_type, previous_status, new_status, summary, occurred_at)
SELECT id, customer_id, device_id, service_type, 101, 101,
       'WORK_ACCEPTED', 'ASSIGNED', 'ACCEPTED',
       'Kỹ thuật viên đã tiếp nhận phiếu bảo dưỡng (dữ liệu mẫu)',
       NOW(6) - INTERVAL 25 HOUR
FROM work_orders WHERE order_code = 'WO-DEMO-002';

INSERT INTO service_history
    (work_order_id, customer_id, device_id, service_type, actor_id, technician_id,
     event_type, previous_status, new_status, summary, occurred_at)
SELECT id, customer_id, device_id, service_type, 101, 101,
       'MATERIAL_USED', NULL, NULL,
       'Đã sử dụng 1 tụ điện máy lạnh (dữ liệu mẫu)',
       NOW(6) - INTERVAL 24 HOUR
FROM work_orders WHERE order_code = 'WO-DEMO-002';

INSERT INTO service_history
    (work_order_id, customer_id, device_id, service_type, actor_id, technician_id,
     event_type, previous_status, new_status, summary, occurred_at)
SELECT id, customer_id, device_id, service_type, 201, NULL,
       'RESULT_APPROVED', 'SUBMITTED', 'COMPLETED',
       'Kết quả bảo dưỡng đã được xác nhận (dữ liệu mẫu)',
       NOW(6) - INTERVAL 24 HOUR
FROM work_orders WHERE order_code = 'WO-DEMO-002';

COMMIT;
