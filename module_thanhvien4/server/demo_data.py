from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from .app.database import Base
from .app.models import Material, WorkOrder, WorkOrderTechnician


def initialize_demo_database(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        existing_codes = set(session.scalars(select(WorkOrder.order_code)).all())
        now = datetime.now(timezone.utc)
        if "DEMO-WO-001" not in existing_codes:
            order = WorkOrder(
                order_code="DEMO-WO-001",
                technical_team_id=7,
                customer_id=9001,
                customer_name="Khách hàng mẫu",
                customer_phone="0900000001",
                device_id=9101,
                device_name="Máy lạnh mẫu",
                device_brand="Demo",
                device_model="AC-12000",
                device_serial_number="DEMO-AC-001",
                service_type="REPAIR",
                request_description="Máy lạnh hoạt động nhưng không làm mát",
                service_address="Địa chỉ mẫu",
                appointment_at=now + timedelta(days=1),
                status="ASSIGNED",
            )
            order.technicians.append(WorkOrderTechnician(technician_id=101))
            session.add(order)
        if "DEMO-WO-002" not in existing_codes:
            order = WorkOrder(
                order_code="DEMO-WO-002",
                technical_team_id=7,
                customer_id=9002,
                customer_name="Khách hàng thử nghiệm",
                customer_phone="0900000002",
                device_id=9102,
                device_name="Tủ lạnh mẫu",
                device_brand="Demo",
                device_model="RF-300",
                device_serial_number="DEMO-RF-002",
                service_type="MAINTENANCE",
                request_description="Kiểm tra thiết bị sau bảo dưỡng",
                service_address="Địa chỉ mẫu",
                appointment_at=now + timedelta(days=2),
                status="SUBMITTED",
                inspection_result="Thiết bị đã được kiểm tra",
                work_performed="Đã vệ sinh và kiểm tra vận hành",
                final_result="Thiết bị hoạt động bình thường",
            )
            order.technicians.append(WorkOrderTechnician(technician_id=101))
            session.add(order)

        existing_material_codes = set(session.scalars(select(Material.code)).all())
        if "DEMO-CAP-01" not in existing_material_codes:
            session.add(
                Material(
                    code="DEMO-CAP-01",
                    name="Tụ điện mẫu",
                    unit="cái",
                    stock_quantity=Decimal("10"),
                    unit_price=Decimal("50000"),
                    is_active=True,
                )
            )
        if "DEMO-FILTER-01" not in existing_material_codes:
            session.add(
                Material(
                    code="DEMO-FILTER-01",
                    name="Lưới lọc mẫu",
                    unit="cái",
                    stock_quantity=Decimal("20"),
                    unit_price=Decimal("25000"),
                    is_active=True,
                )
            )
        session.commit()
