from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .auth import Actor, get_current_actor, require_role
from .controllers import TechnicalServiceController
from .database import get_db
from .schemas import (
    MaterialRead,
    MaterialUsageCreate,
    ProgressUpdate,
    ReviewRequest,
    ServiceHistoryRead,
    SubmitResult,
    WorkLogCreate,
    WorkLogRead,
    WorkOrderMaterialRead,
    WorkOrderRead,
    WorkOrderStatus,
)


router = APIRouter(prefix="/api/v1/technical", tags=["technical-service"])


def controller(session: Session = Depends(get_db)) -> TechnicalServiceController:
    return TechnicalServiceController(session)


@router.get("/work-orders", response_model=list[WorkOrderRead])
def get_work_orders(
    status: Optional[WorkOrderStatus] = None,
    search: Optional[str] = Query(default=None, max_length=150),
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.work_orders(actor, status=status, search=search)


@router.get("/work-orders/{work_order_id}", response_model=WorkOrderRead)
def get_work_order(
    work_order_id: int,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.work_order(actor, work_order_id)


@router.post("/work-orders/{work_order_id}/accept", response_model=WorkOrderRead)
def accept_work_order(
    work_order_id: int,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.accept(actor, work_order_id)


@router.patch("/work-orders/{work_order_id}/progress", response_model=WorkOrderRead)
def update_progress(
    work_order_id: int,
    data: ProgressUpdate,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.progress(actor, work_order_id, data)


@router.get("/work-orders/{work_order_id}/logs", response_model=list[WorkLogRead])
def get_logs(
    work_order_id: int,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.logs(actor, work_order_id)


@router.post(
    "/work-orders/{work_order_id}/logs",
    response_model=WorkLogRead,
    status_code=201,
)
def create_log(
    work_order_id: int,
    data: WorkLogCreate,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.add_log(actor, work_order_id, data)


@router.get("/materials", response_model=list[MaterialRead])
def get_materials(
    search: Optional[str] = Query(default=None, max_length=150),
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    require_role(actor, "technician", "technical_lead", "manager", "admin")
    return service.materials(search)


@router.get(
    "/work-orders/{work_order_id}/materials",
    response_model=list[WorkOrderMaterialRead],
)
def get_work_order_materials(
    work_order_id: int,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.work_order_materials(actor, work_order_id)


@router.post(
    "/work-orders/{work_order_id}/materials",
    response_model=WorkOrderMaterialRead,
    status_code=201,
)
def add_material(
    work_order_id: int,
    data: MaterialUsageCreate,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.add_material(actor, work_order_id, data)


@router.post("/work-orders/{work_order_id}/submit", response_model=WorkOrderRead)
def submit_result(
    work_order_id: int,
    data: SubmitResult,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.submit(actor, work_order_id, data)


@router.post("/work-orders/{work_order_id}/review", response_model=WorkOrderRead)
def review_result(
    work_order_id: int,
    data: ReviewRequest,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.review(actor, work_order_id, data)


@router.get("/history", response_model=list[ServiceHistoryRead])
def get_history(
    customer_id: Optional[int] = Query(default=None, gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    service_type: Optional[str] = Query(default=None, max_length=50),
    technician_id: Optional[int] = Query(default=None, gt=0),
    from_at: Optional[datetime] = None,
    to_at: Optional[datetime] = None,
    service: TechnicalServiceController = Depends(controller),
    actor: Actor = Depends(get_current_actor),
):
    return service.history(
        actor,
        customer_id=customer_id,
        device_id=device_id,
        service_type=service_type,
        technician_id=technician_id,
        from_at=from_at,
        to_at=to_at,
    )
