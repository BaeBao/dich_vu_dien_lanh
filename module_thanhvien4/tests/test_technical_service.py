import unittest
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from server.app.auth import Actor, TECHNICIAN, TECHNICAL_LEAD
from server.app.database import Base
from server.app.models import (
    Material,
    ServiceHistory,
    WorkOrder,
    WorkOrderTechnician,
)
from server.app.schemas import (
    MaterialUsageCreate,
    ProgressUpdate,
    ReviewRequest,
    SubmitResult,
)
from server.app.services import (
    accept_work_order,
    add_material_usage,
    get_work_order,
    review_result,
    search_service_history,
    submit_result,
    update_progress,
)


class TechnicalServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        self.session = Session(engine)
        self.technician = Actor(101, TECHNICIAN)
        self.lead = Actor(201, TECHNICAL_LEAD, team_id=7)
        self.order = WorkOrder(
            order_code="WO-001",
            technical_team_id=7,
            customer_id=11,
            customer_name="Khách hàng",
            device_id=21,
            device_name="Máy lạnh",
            service_type="REPAIR",
            request_description="Không lạnh",
            service_address="Đà Nẵng",
            status="ASSIGNED",
        )
        self.order.technicians.append(WorkOrderTechnician(technician_id=101))
        self.session.add(self.order)
        self.session.add(
            Material(
                code="CAP-01",
                name="Tụ điện",
                unit="cái",
                stock_quantity=Decimal("3"),
                unit_price=Decimal("50"),
                is_active=True,
            )
        )
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()

    def test_assigned_technician_can_view_only_assigned_order(self) -> None:
        self.assertEqual(get_work_order(self.session, self.order.id, self.technician).id, self.order.id)
        with self.assertRaises(HTTPException) as error:
            get_work_order(self.session, self.order.id, Actor(102, TECHNICIAN))
        self.assertEqual(error.exception.status_code, 403)

    def test_accept_before_progress_and_status_history(self) -> None:
        with self.assertRaises(HTTPException) as error:
            update_progress(
                self.session,
                self.order.id,
                self.technician,
                ProgressUpdate(equipment_condition="Hư hỏng"),
            )
        self.assertEqual(error.exception.status_code, 409)

        accept_work_order(self.session, self.order.id, self.technician)
        updated = update_progress(
            self.session,
            self.order.id,
            self.technician,
            ProgressUpdate(
                inspection_result="Tụ điện hỏng",
                work_performed="Thay tụ điện",
            ),
        )
        self.assertEqual(updated.status, "IN_PROGRESS")
        self.assertIsNotNone(updated.started_at)
        self.assertIsNotNone(
            self.session.scalar(select(ServiceHistory).order_by(ServiceHistory.id.desc()))
        )

    def test_material_quantity_is_valid_and_stock_is_checked(self) -> None:
        accept_work_order(self.session, self.order.id, self.technician)
        material = self.session.scalar(select(Material))
        assert material is not None

        usage = add_material_usage(
            self.session,
            self.order.id,
            self.technician,
            MaterialUsageCreate(material_id=material.id, quantity=Decimal("1.5")),
        )
        self.assertEqual(usage.quantity, Decimal("1.5"))
        self.assertEqual(material.stock_quantity, Decimal("1.5"))

        with self.assertRaises(HTTPException) as error:
            add_material_usage(
                self.session,
                self.order.id,
                self.technician,
                MaterialUsageCreate(material_id=material.id, quantity=Decimal("2")),
            )
        self.assertEqual(error.exception.status_code, 409)

    def test_only_team_lead_can_confirm_submitted_result(self) -> None:
        accept_work_order(self.session, self.order.id, self.technician)
        update_progress(
            self.session,
            self.order.id,
            self.technician,
            ProgressUpdate(
                inspection_result="Đã kiểm tra",
                work_performed="Đã sửa",
            ),
        )
        submit_result(
            self.session,
            self.order.id,
            self.technician,
            SubmitResult(final_result="Thiết bị hoạt động bình thường"),
        )

        with self.assertRaises(HTTPException) as error:
            review_result(
                self.session,
                self.order.id,
                Actor(102, TECHNICIAN),
                ReviewRequest(action="APPROVE", note="Đã kiểm tra"),
            )
        self.assertEqual(error.exception.status_code, 403)

        completed = review_result(
            self.session,
            self.order.id,
            self.lead,
            ReviewRequest(action="APPROVE", note="Đạt"),
        )
        self.assertEqual(completed.status, "COMPLETED")
        self.assertIsNotNone(completed.completed_at)

    def test_history_is_scope_limited_for_technician(self) -> None:
        accept_work_order(self.session, self.order.id, self.technician)
        history = search_service_history(
            self.session,
            self.technician,
            technician_id=self.technician.id,
        )
        self.assertGreaterEqual(len(history), 1)
        with self.assertRaises(HTTPException) as error:
            search_service_history(
                self.session,
                self.technician,
                technician_id=999,
            )
        self.assertEqual(error.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
