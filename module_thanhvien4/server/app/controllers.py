"""HTTP business orchestration for member 4."""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from . import services
from .auth import Actor
from .schemas import (
    MaterialUsageCreate,
    ProgressUpdate,
    ReviewRequest,
    SubmitResult,
    WorkLogCreate,
    WorkOrderStatus,
)


class TechnicalServiceController:
    def __init__(self, session: Session) -> None:
        self.session = session

    def work_orders(
        self,
        actor: Actor,
        status: Optional[WorkOrderStatus] = None,
        search: Optional[str] = None,
    ):
        return services.list_work_orders(
            self.session, actor, status=status, search=search
        )

    def work_order(self, actor: Actor, work_order_id: int):
        return services.get_work_order(self.session, work_order_id, actor)

    def accept(self, actor: Actor, work_order_id: int):
        return services.accept_work_order(self.session, work_order_id, actor)

    def progress(self, actor: Actor, work_order_id: int, data: ProgressUpdate):
        return services.update_progress(self.session, work_order_id, actor, data)

    def logs(self, actor: Actor, work_order_id: int):
        return services.list_work_logs(self.session, work_order_id, actor)

    def add_log(
        self, actor: Actor, work_order_id: int, data: WorkLogCreate
    ):
        return services.create_work_log(self.session, work_order_id, actor, data)

    def materials(self, search: Optional[str]):
        return services.list_materials(self.session, search)

    def work_order_materials(self, actor: Actor, work_order_id: int):
        return services.list_work_order_materials(
            self.session, work_order_id, actor
        )

    def add_material(
        self,
        actor: Actor,
        work_order_id: int,
        data: MaterialUsageCreate,
    ):
        return services.add_material_usage(
            self.session, work_order_id, actor, data
        )

    def submit(
        self, actor: Actor, work_order_id: int, data: SubmitResult
    ):
        return services.submit_result(
            self.session, work_order_id, actor, data
        )

    def review(
        self, actor: Actor, work_order_id: int, data: ReviewRequest
    ):
        return services.review_result(
            self.session, work_order_id, actor, data
        )

    def history(
        self,
        actor: Actor,
        *,
        customer_id: Optional[int],
        device_id: Optional[int],
        service_type: Optional[str],
        technician_id: Optional[int],
        from_at: Optional[datetime],
        to_at: Optional[datetime],
    ):
        return services.search_service_history(
            self.session,
            actor,
            customer_id=customer_id,
            device_id=device_id,
            service_type=service_type,
            technician_id=technician_id,
            from_at=from_at,
            to_at=to_at,
        )
