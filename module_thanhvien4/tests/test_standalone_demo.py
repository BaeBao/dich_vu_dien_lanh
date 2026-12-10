import unittest
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from server.app.models import Material, WorkOrder, WorkOrderTechnician
from server.demo_data import initialize_demo_database


class StandaloneDemoTests(unittest.TestCase):
    def test_initialization_creates_sample_orders_and_materials_idempotently(self) -> None:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        try:
            initialize_demo_database(engine)
            initialize_demo_database(engine)

            with Session(engine) as session:
                orders = list(
                    session.scalars(
                        select(WorkOrder).order_by(WorkOrder.order_code)
                    ).all()
                )
                materials = list(session.scalars(select(Material)).all())
                assignments = list(
                    session.scalars(select(WorkOrderTechnician)).all()
                )

                self.assertEqual(
                    [order.order_code for order in orders],
                    ["DEMO-WO-001", "DEMO-WO-002"],
                )
                self.assertEqual(
                    [order.status for order in orders],
                    ["ASSIGNED", "SUBMITTED"],
                )
                self.assertEqual(len(assignments), 2)
                self.assertEqual(len(materials), 2)
                self.assertEqual(
                    sum((item.stock_quantity for item in materials), Decimal("0")),
                    Decimal("30.000"),
                )
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
