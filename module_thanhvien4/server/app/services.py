from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .auth import ADMIN, MANAGER, TECHNICAL_LEAD, TECHNICIAN, Actor, require_role
from .models import (
    Material,
    ServiceHistory,
    WorkLog,
    WorkOrder,
    WorkOrderMaterial,
    WorkOrderTechnician,
)
from .schemas import (
    MaterialUsageCreate,
    ProgressUpdate,
    ReviewAction,
    ReviewRequest,
    SubmitResult,
    WorkLogCreate,
    WorkOrderStatus,
)


ALLOWED_ROLES = (TECHNICIAN, TECHNICAL_LEAD, MANAGER, ADMIN)


def _order(session: Session, order_id: int, *, lock: bool = False) -> WorkOrder:
    query = (
        select(WorkOrder)
        .where(WorkOrder.id == order_id)
        .options(selectinload(WorkOrder.technicians))
    )
    if lock:
        query = query.with_for_update()
    order = session.scalar(query)
    if order is None:
        raise HTTPException(404, "Không tìm thấy phiếu công việc")
    return order


def _require_assignment(session: Session, order_id: int, actor: Actor) -> None:
    assigned = session.scalar(
        select(WorkOrderTechnician.id).where(
            WorkOrderTechnician.work_order_id == order_id,
            WorkOrderTechnician.technician_id == actor.id,
        )
    )
    if assigned is None:
        raise HTTPException(403, "Phiếu công việc không được phân công cho bạn")


def _require_team(order: WorkOrder, actor: Actor) -> None:
    if actor.team_id is None or order.technical_team_id != actor.team_id:
        raise HTTPException(403, "Phiếu công việc nằm ngoài phạm vi nhóm kỹ thuật của bạn")


def _history(
    session: Session,
    order: WorkOrder,
    *,
    actor_id: int,
    technician_id: int | None = None,
    event_type: str,
    summary: str,
    previous_status: str | None = None,
    new_status: str | None = None,
) -> None:
    session.add(
        ServiceHistory(
            work_order_id=order.id,
            customer_id=order.customer_id,
            device_id=order.device_id,
            service_type=order.service_type,
            actor_id=actor_id,
            technician_id=technician_id,
            event_type=event_type,
            previous_status=previous_status,
            new_status=new_status,
            summary=summary,
            occurred_at=datetime.now(timezone.utc),
        )
    )


def list_work_orders(
    session: Session,
    actor: Actor,
    *,
    status: Optional[WorkOrderStatus] = None,
    search: Optional[str] = None,
) -> list[WorkOrder]:
    require_role(actor, *ALLOWED_ROLES)
    query = select(WorkOrder).options(selectinload(WorkOrder.technicians))
    if actor.role == TECHNICIAN:
        query = query.join(WorkOrderTechnician).where(
            WorkOrderTechnician.technician_id == actor.id
        )
    elif actor.role == TECHNICAL_LEAD:
        _team_required(actor)
        query = query.where(WorkOrder.technical_team_id == actor.team_id)
    if status is not None:
        query = query.where(WorkOrder.status == status.value)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(
            WorkOrder.order_code.like(term)
            | WorkOrder.customer_name.like(term)
            | WorkOrder.device_name.like(term)
            | WorkOrder.device_serial_number.like(term)
        )
    return list(session.scalars(query.order_by(WorkOrder.appointment_at, WorkOrder.id)).all())


def _team_required(actor: Actor) -> None:
    if actor.team_id is None:
        raise HTTPException(403, "Thiếu phạm vi nhóm kỹ thuật")


def get_work_order(session: Session, order_id: int, actor: Actor) -> WorkOrder:
    require_role(actor, *ALLOWED_ROLES)
    order = _order(session, order_id)
    if actor.role == TECHNICIAN:
        _require_assignment(session, order_id, actor)
    elif actor.role == TECHNICAL_LEAD:
        _require_team(order, actor)
    return order


def accept_work_order(session: Session, order_id: int, actor: Actor) -> WorkOrder:
    require_role(actor, TECHNICIAN)
    order = _order(session, order_id, lock=True)
    _require_assignment(session, order_id, actor)
    if order.status != WorkOrderStatus.ASSIGNED.value:
        raise HTTPException(409, "Chỉ phiếu ở trạng thái đã phân công mới được tiếp nhận")
    order.status = WorkOrderStatus.ACCEPTED.value
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=actor.id,
        event_type="WORK_ACCEPTED",
        summary="Kỹ thuật viên đã tiếp nhận công việc",
        previous_status=WorkOrderStatus.ASSIGNED.value,
        new_status=WorkOrderStatus.ACCEPTED.value,
    )
    session.commit()
    session.refresh(order)
    return order


def update_progress(
    session: Session,
    order_id: int,
    actor: Actor,
    update: ProgressUpdate,
) -> WorkOrder:
    require_role(actor, TECHNICIAN)
    order = _order(session, order_id, lock=True)
    _require_assignment(session, order_id, actor)
    if order.status not in (
        WorkOrderStatus.ACCEPTED.value,
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.REWORK_REQUIRED.value,
    ):
        raise HTTPException(409, "Phiếu công việc không cho phép cập nhật tiến độ")
    previous_status = order.status
    for field in update.model_fields_set:
        setattr(order, field, getattr(update, field))
    if order.started_at is None:
        order.started_at = datetime.now(timezone.utc)
    order.status = WorkOrderStatus.IN_PROGRESS.value
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=actor.id,
        event_type="PROGRESS_UPDATED",
        summary="Đã cập nhật tình trạng và tiến độ thực hiện",
        previous_status=previous_status,
        new_status=order.status,
    )
    session.commit()
    session.refresh(order)
    return order


def create_work_log(
    session: Session,
    order_id: int,
    actor: Actor,
    data: WorkLogCreate,
) -> WorkLog:
    require_role(actor, TECHNICIAN)
    order = _order(session, order_id, lock=True)
    _require_assignment(session, order_id, actor)
    if order.status not in (
        WorkOrderStatus.ACCEPTED.value,
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.REWORK_REQUIRED.value,
    ):
        raise HTTPException(409, "Không thể tạo nhật ký ở trạng thái hiện tại")
    log = WorkLog(
        work_order_id=order.id,
        technician_id=actor.id,
        content=data.content,
        step_result=data.step_result,
        image_before_url=data.image_before_url,
        image_after_url=data.image_after_url,
    )
    session.add(log)
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=actor.id,
        event_type="TECHNICAL_LOG_ADDED",
        summary=data.content,
    )
    session.commit()
    session.refresh(log)
    return log


def list_work_logs(session: Session, order_id: int, actor: Actor) -> list[WorkLog]:
    get_work_order(session, order_id, actor)
    return list(
        session.scalars(
            select(WorkLog)
            .where(WorkLog.work_order_id == order_id)
            .order_by(WorkLog.created_at, WorkLog.id)
        ).all()
    )


def list_materials(session: Session, search: Optional[str]) -> list[Material]:
    query = select(Material).where(Material.is_active.is_(True))
    if search:
        term = f"%{search.strip()}%"
        query = query.where(Material.name.like(term) | Material.code.like(term))
    return list(session.scalars(query.order_by(Material.name)).all())


def list_work_order_materials(
    session: Session, order_id: int, actor: Actor
) -> list[WorkOrderMaterial]:
    get_work_order(session, order_id, actor)
    return list(
        session.scalars(
            select(WorkOrderMaterial)
            .where(WorkOrderMaterial.work_order_id == order_id)
            .order_by(WorkOrderMaterial.used_at, WorkOrderMaterial.id)
        ).all()
    )


def add_material_usage(
    session: Session,
    order_id: int,
    actor: Actor,
    data: MaterialUsageCreate,
) -> WorkOrderMaterial:
    require_role(actor, TECHNICIAN)
    order = _order(session, order_id, lock=True)
    _require_assignment(session, order_id, actor)
    if order.status not in (
        WorkOrderStatus.ACCEPTED.value,
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.REWORK_REQUIRED.value,
    ):
        raise HTTPException(409, "Không thể ghi nhận vật tư ở trạng thái hiện tại")
    material = session.scalar(
        select(Material)
        .where(Material.id == data.material_id, Material.is_active.is_(True))
        .with_for_update()
    )
    if material is None:
        raise HTTPException(404, "Không tìm thấy vật tư")
    if material.stock_quantity < data.quantity:
        raise HTTPException(409, "Số lượng vật tư vượt quá tồn kho")
    material.stock_quantity = Decimal(material.stock_quantity) - data.quantity
    usage = WorkOrderMaterial(
        work_order_id=order.id,
        material_id=material.id,
        technician_id=actor.id,
        quantity=data.quantity,
        unit_price_at_use=material.unit_price,
    )
    session.add(usage)
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=actor.id,
        event_type="MATERIAL_USED",
        summary=f"Đã sử dụng {data.quantity} {material.unit} {material.name}",
    )
    session.commit()
    session.refresh(usage)
    return usage


def submit_result(
    session: Session,
    order_id: int,
    actor: Actor,
    data: SubmitResult,
) -> WorkOrder:
    require_role(actor, TECHNICIAN)
    order = _order(session, order_id, lock=True)
    _require_assignment(session, order_id, actor)
    if order.status not in (
        WorkOrderStatus.ACCEPTED.value,
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.REWORK_REQUIRED.value,
    ):
        raise HTTPException(409, "Không thể gửi kết quả ở trạng thái hiện tại")
    if not order.inspection_result or not order.work_performed:
        raise HTTPException(422, "Phải ghi nhận kết quả kiểm tra và công việc đã thực hiện")
    previous_status = order.status
    order.final_result = data.final_result
    order.status = WorkOrderStatus.SUBMITTED.value
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=actor.id,
        event_type="RESULT_SUBMITTED",
        summary=order.final_result,
        previous_status=previous_status,
        new_status=order.status,
    )
    session.commit()
    session.refresh(order)
    return order


def review_result(
    session: Session,
    order_id: int,
    actor: Actor,
    data: ReviewRequest,
) -> WorkOrder:
    require_role(actor, TECHNICAL_LEAD)
    order = _order(session, order_id, lock=True)
    _require_team(order, actor)
    if order.status != WorkOrderStatus.SUBMITTED.value:
        raise HTTPException(409, "Chỉ có thể kiểm tra phiếu đã gửi kết quả")
    previous_status = order.status
    if data.action == ReviewAction.APPROVE:
        order.status = WorkOrderStatus.COMPLETED.value
        order.completed_at = datetime.now(timezone.utc)
        event_type = "RESULT_APPROVED"
    else:
        order.status = WorkOrderStatus.REWORK_REQUIRED.value
        event_type = "REWORK_REQUESTED"
    _history(
        session,
        order,
        actor_id=actor.id,
        technician_id=None,
        event_type=event_type,
        summary=data.note,
        previous_status=previous_status,
        new_status=order.status,
    )
    session.commit()
    session.refresh(order)
    return order


def search_service_history(
    session: Session,
    actor: Actor,
    *,
    customer_id: Optional[int] = None,
    device_id: Optional[int] = None,
    service_type: Optional[str] = None,
    technician_id: Optional[int] = None,
    from_at: Optional[datetime] = None,
    to_at: Optional[datetime] = None,
) -> list[ServiceHistory]:
    require_role(actor, *ALLOWED_ROLES)
    if actor.role == TECHNICIAN:
        if technician_id is not None and technician_id != actor.id:
            raise HTTPException(403, "Kỹ thuật viên chỉ tra cứu lịch sử của chính mình")
        technician_id = actor.id
    elif actor.role == TECHNICAL_LEAD:
        _team_required(actor)
    if from_at and to_at and from_at > to_at:
        raise HTTPException(422, "Thời gian bắt đầu phải trước thời gian kết thúc")
    query = select(ServiceHistory)
    if actor.role == TECHNICAL_LEAD:
        query = query.join(WorkOrder, ServiceHistory.work_order_id == WorkOrder.id).where(
            WorkOrder.technical_team_id == actor.team_id
        )
    for column, value in (
        (ServiceHistory.customer_id, customer_id),
        (ServiceHistory.device_id, device_id),
        (ServiceHistory.service_type, service_type),
        (ServiceHistory.technician_id, technician_id),
    ):
        if value is not None:
            query = query.where(column == value)
    if from_at is not None:
        query = query.where(ServiceHistory.occurred_at >= from_at)
    if to_at is not None:
        query = query.where(ServiceHistory.occurred_at <= to_at)
    return list(
        session.scalars(query.order_by(ServiceHistory.occurred_at.desc()).limit(500)).all()
    )
