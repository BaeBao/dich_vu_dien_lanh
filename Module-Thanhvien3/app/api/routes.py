from datetime import datetime
import time
import jwt

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import hash_password, require_auth, verify_password
from app.database import get_db
from app.config import settings
from app.models import Account, Appointment, AppointmentStatus, Assignment, AssignmentHistory, AssignmentStatus, RequestStatus, ServiceRequest, Technician
from app.schemas import (
    AppointmentCreate, AppointmentOut, AppointmentUpdate,
    AssignmentCreate, AssignmentHistoryOut, AssignmentOut,
    CancelRequest, LoginRequest, LoginResponse, ReassignCreate, RequestCreate, RequestOut, RequestUpdate,
    TechnicianCreate, TechnicianOut, TechnicianUpdate,
)

router = APIRouter(prefix="/api/v1")
AuthDep = Depends(require_auth)


def get_request(db: Session, request_id: int) -> ServiceRequest:
    item = db.get(ServiceRequest, request_id)
    if not item:
        raise HTTPException(status_code=404, detail="Khong tim thay yeu cau dich vu")
    return item


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    account = db.scalar(select(Account).where(Account.username == payload.username.strip()))
    if not account or not account.is_active or not verify_password(payload.password, account.password_hash):
        raise HTTPException(status_code=401, detail="Tai khoan hoac mat khau khong dung")

    now = int(time.time())
    expires_in = 8 * 60 * 60
    token = jwt.encode(
        {
            "sub": str(account.id),
            "username": account.username,
            "role": account.role,
            "iat": now,
            "exp": now + expires_in,
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    return LoginResponse(
        access_token=token,
        expires_in=expires_in,
        username=account.username,
        full_name=account.full_name,
        role=account.role,
    )


@router.get("/auth/me")
def current_account(auth: dict = Depends(require_auth)):
    return {
        "username": auth.get("username"),
        "role": auth.get("role"),
        "subject": auth.get("sub"),
        "authenticated": True,
    }


@router.get("/requests", response_model=list[RequestOut])
def list_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    customer_id: int | None = None,
    search: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    auth: dict = AuthDep,
):
    stmt = select(ServiceRequest)
    if status_filter:
        stmt = stmt.where(ServiceRequest.status == status_filter)
    if customer_id:
        stmt = stmt.where(ServiceRequest.customer_id == customer_id)
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(ServiceRequest.description.ilike(pattern))
    return list(db.scalars(stmt.order_by(ServiceRequest.id.desc()).limit(limit)))


@router.post("/requests", response_model=RequestOut, status_code=201)
def create_request(payload: RequestCreate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = ServiceRequest(**payload.model_dump(), status=RequestStatus.PENDING.value, requested_at=datetime.now())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/requests/{request_id}", response_model=RequestOut)
def get_request_detail(request_id: int, db: Session = Depends(get_db), auth: dict = AuthDep):
    return get_request(db, request_id)


@router.patch("/requests/{request_id}", response_model=RequestOut)
def update_request(request_id: int, payload: RequestUpdate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = get_request(db, request_id)
    if item.status not in {RequestStatus.PENDING.value, RequestStatus.CONFIRMED.value}:
        raise HTTPException(409, "Chi co the sua yeu cau chua bat dau xu ly")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/requests/{request_id}", status_code=204)
def delete_request(request_id: int, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = get_request(db, request_id)
    if item.status not in {RequestStatus.PENDING.value, RequestStatus.CANCELLED.value}:
        raise HTTPException(409, "Khong the xoa yeu cau da duoc xu ly")
    db.delete(item)
    db.commit()
    return None


@router.post("/requests/{request_id}/confirm", response_model=RequestOut)
def confirm_request(request_id: int, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = get_request(db, request_id)
    if item.status != RequestStatus.PENDING.value:
        raise HTTPException(409, "Yeu cau phai o trang thai cho xac nhan")
    item.status = RequestStatus.CONFIRMED.value
    item.confirmed_at = datetime.now()
    db.commit()
    db.refresh(item)
    return item


@router.post("/requests/{request_id}/cancel", response_model=RequestOut)
def cancel_request(request_id: int, payload: CancelRequest, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = get_request(db, request_id)
    if item.status == RequestStatus.TECHNICALLY_COMPLETED.value:
        raise HTTPException(409, "Khong the huy yeu cau da hoan thanh ky thuat")
    item.status = RequestStatus.CANCELLED.value
    item.cancelled_at = datetime.now()
    item.cancellation_reason = payload.reason
    db.commit()
    db.refresh(item)
    return item


@router.get("/appointments", response_model=list[AppointmentOut])
def list_appointments(request_id: int | None = None, db: Session = Depends(get_db), auth: dict = AuthDep):
    stmt = select(Appointment)
    if request_id:
        stmt = stmt.where(Appointment.request_id == request_id)
    return list(db.scalars(stmt.order_by(Appointment.appointment_date.desc(), Appointment.start_time.desc())))


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
def create_appointment(payload: AppointmentCreate, db: Session = Depends(get_db), auth: dict = AuthDep):
    get_request(db, payload.request_id)
    item = Appointment(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/appointments/{appointment_id}", response_model=AppointmentOut)
def update_appointment(appointment_id: int, payload: AppointmentUpdate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = db.get(Appointment, appointment_id)
    if not item:
        raise HTTPException(404, "Khong tim thay lich hen")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/appointments/{appointment_id}", status_code=204)
def delete_appointment(appointment_id: int, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = db.get(Appointment, appointment_id)
    if not item:
        raise HTTPException(404, "Khong tim thay lich hen")
    db.delete(item)
    db.commit()
    return None


@router.get("/technicians", response_model=list[TechnicianOut])
def list_technicians(active_only: bool = False, db: Session = Depends(get_db), auth: dict = AuthDep):
    stmt = select(Technician)
    if active_only:
        stmt = stmt.where(Technician.is_active == 1)
    return list(db.scalars(stmt.order_by(Technician.full_name)))


@router.post("/technicians", response_model=TechnicianOut, status_code=201)
def create_technician(payload: TechnicianCreate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = Technician(**payload.model_dump(), is_active=1)
    db.add(item)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(409, "Ma nhan vien hoac user_id da ton tai") from exc
    db.refresh(item)
    return item


@router.patch("/technicians/{technician_id}", response_model=TechnicianOut)
def update_technician(technician_id: int, payload: TechnicianUpdate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = db.get(Technician, technician_id)
    if not item:
        raise HTTPException(404, "Khong tim thay ky thuat vien")
    data = payload.model_dump(exclude_unset=True)
    if "is_active" in data:
        data["is_active"] = 1 if data["is_active"] else 0
    for key, value in data.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.get("/assignments", response_model=list[AssignmentOut])
def list_assignments(request_id: int | None = None, technician_id: int | None = None, db: Session = Depends(get_db), auth: dict = AuthDep):
    stmt = select(Assignment)
    if request_id:
        stmt = stmt.where(Assignment.request_id == request_id)
    if technician_id:
        stmt = stmt.where(Assignment.technician_id == technician_id)
    return list(db.scalars(stmt.order_by(Assignment.id.desc())))


@router.post("/assignments", response_model=AssignmentOut, status_code=201)
def create_assignment(payload: AssignmentCreate, db: Session = Depends(get_db), auth: dict = AuthDep):
    request_item = get_request(db, payload.request_id)
    technician = db.get(Technician, payload.technician_id)
    if not technician or not technician.is_active:
        raise HTTPException(404, "Ky thuat vien khong ton tai hoac dang khong hoat dong")
    if request_item.status in {RequestStatus.CANCELLED.value, RequestStatus.TECHNICALLY_COMPLETED.value}:
        raise HTTPException(409, "Yeu cau khong the tiep tuc phan cong")

    existing = db.scalar(select(Assignment).where(
        Assignment.request_id == payload.request_id,
        Assignment.assignment_status.in_([AssignmentStatus.ASSIGNED.value, AssignmentStatus.ACCEPTED.value, AssignmentStatus.IN_PROGRESS.value]),
    ))
    if existing:
        raise HTTPException(409, "Yeu cau dang co ky thuat vien dang xu ly")

    item = Assignment(**payload.model_dump(), assignment_status=AssignmentStatus.ASSIGNED.value)
    db.add(item)
    db.flush()
    db.add(AssignmentHistory(
        assignment_id=item.id, request_id=item.request_id, technician_id=item.technician_id,
        action="assigned", note=item.note, actor_id=item.assigned_by,
    ))
    request_item.status = RequestStatus.ASSIGNED.value
    db.commit()
    db.refresh(item)
    return item


@router.post("/assignments/{assignment_id}/accept", response_model=AssignmentOut)
def accept_assignment(assignment_id: int, note: str | None = None, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = db.get(Assignment, assignment_id)
    if not item:
        raise HTTPException(404, "Khong tim thay phan cong")
    if item.assignment_status != AssignmentStatus.ASSIGNED.value:
        raise HTTPException(409, "Chi phan cong moi co the nhan viec")
    item.assignment_status = AssignmentStatus.ACCEPTED.value
    item.accepted_at = datetime.now()
    db.add(AssignmentHistory(
        assignment_id=item.id, request_id=item.request_id, technician_id=item.technician_id,
        action="accepted", note=note,
    ))
    item.request.status = RequestStatus.ACCEPTED.value
    db.commit()
    db.refresh(item)
    return item


@router.post("/assignments/{assignment_id}/reassign", response_model=AssignmentOut)
def reassign_assignment(assignment_id: int, payload: ReassignCreate, db: Session = Depends(get_db), auth: dict = AuthDep):
    item = db.get(Assignment, assignment_id)
    if not item:
        raise HTTPException(404, "Khong tim thay phan cong")
    if item.assignment_status in {
        AssignmentStatus.COMPLETED.value,
        AssignmentStatus.CANCELLED.value,
        AssignmentStatus.REASSIGNED.value,
    }:
        raise HTTPException(409, "Chi dieu chuyen duoc phan cong dang hoat dong")
    technician = db.get(Technician, payload.technician_id)
    if not technician or not technician.is_active:
        raise HTTPException(404, "Ky thuat vien moi khong ton tai hoac dang khong hoat dong")
    if item.technician_id == payload.technician_id:
        raise HTTPException(409, "Phan cong dang chon cung ky thuat vien")

    old_status = item.assignment_status
    item.assignment_status = AssignmentStatus.REASSIGNED.value
    db.add(AssignmentHistory(
        assignment_id=item.id, request_id=item.request_id, technician_id=item.technician_id,
        action="reassigned", note=f"Da chuyen sang ky thuat vien #{payload.technician_id}. {payload.note or ''}", actor_id=payload.actor_id,
    ))
    new_item = Assignment(
        request_id=item.request_id, technician_id=payload.technician_id,
        assigned_by=payload.actor_id, note=payload.note,
        assignment_status=AssignmentStatus.ASSIGNED.value,
    )
    db.add(new_item)
    db.flush()
    db.add(AssignmentHistory(
        assignment_id=new_item.id, request_id=new_item.request_id, technician_id=new_item.technician_id,
        action="assigned", note=payload.note, actor_id=payload.actor_id,
    ))
    item.request.status = RequestStatus.ASSIGNED.value
    db.commit()
    db.refresh(new_item)
    return new_item


@router.get("/assignments/history/{request_id}", response_model=list[AssignmentHistoryOut])
def assignment_history(request_id: int, db: Session = Depends(get_db), auth: dict = AuthDep):
    get_request(db, request_id)
    stmt = select(AssignmentHistory).where(AssignmentHistory.request_id == request_id).order_by(AssignmentHistory.created_at.desc())
    return list(db.scalars(stmt))


@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db), auth: dict = AuthDep):
    counts = dict(db.execute(
        select(ServiceRequest.status, func.count(ServiceRequest.id)).group_by(ServiceRequest.status)
    ).all())
    return {
        "requests": {
            "total": db.scalar(select(func.count(ServiceRequest.id))) or 0,
            "pending": counts.get(RequestStatus.PENDING.value, 0),
            "confirmed": counts.get(RequestStatus.CONFIRMED.value, 0),
            "assigned": counts.get(RequestStatus.ASSIGNED.value, 0),
            "accepted": counts.get(RequestStatus.ACCEPTED.value, 0),
            "in_progress": counts.get(RequestStatus.IN_PROGRESS.value, 0),
            "technically_completed": counts.get(RequestStatus.TECHNICALLY_COMPLETED.value, 0),
            "cancelled": counts.get(RequestStatus.CANCELLED.value, 0),
        },
        "appointments": db.scalar(select(func.count(Appointment.id)).where(Appointment.status == AppointmentStatus.SCHEDULED.value)) or 0,
        "active_assignments": db.scalar(select(func.count(Assignment.id)).where(
            Assignment.assignment_status.in_([AssignmentStatus.ASSIGNED.value, AssignmentStatus.ACCEPTED.value, AssignmentStatus.IN_PROGRESS.value])
        )) or 0,
        "technicians": db.scalar(select(func.count(Technician.id)).where(Technician.is_active == 1)) or 0,
    }
