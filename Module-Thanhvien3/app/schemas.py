from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(ORMModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=200)


class LoginResponse(ORMModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    username: str
    full_name: str
    role: str


class RequestCreate(ORMModel):
    customer_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    device_id: int | None = Field(default=None, gt=0)
    service_id: int = Field(gt=0)
    request_type: Literal["installation", "maintenance", "warranty", "repair", "package"]
    description: str | None = Field(default=None, max_length=3000)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


class RequestUpdate(ORMModel):
    location_id: int | None = Field(default=None, gt=0)
    device_id: int | None = Field(default=None, gt=0)
    service_id: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=3000)
    priority: Literal["low", "normal", "high", "urgent"] | None = None


class RequestOut(ORMModel):
    id: int
    customer_id: int
    location_id: int
    device_id: int | None
    service_id: int
    request_type: str
    description: str | None
    priority: str
    status: str
    requested_at: datetime
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    created_at: datetime
    updated_at: datetime


class CancelRequest(ORMModel):
    reason: str = Field(min_length=3, max_length=1000)


class AppointmentCreate(ORMModel):
    request_id: int = Field(gt=0)
    appointment_date: date
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    note: str | None = Field(default=None, max_length=1000)


class AppointmentUpdate(ORMModel):
    appointment_date: date | None = None
    start_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    status: Literal["scheduled", "rescheduled", "completed", "cancelled"] | None = None
    note: str | None = Field(default=None, max_length=1000)


class AppointmentOut(ORMModel):
    id: int
    request_id: int
    appointment_date: date
    start_time: str
    end_time: str | None
    status: str
    note: str | None
    created_at: datetime
    updated_at: datetime


class TechnicianCreate(ORMModel):
    user_id: int = Field(gt=0)
    employee_code: str = Field(min_length=2, max_length=30)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    skill: str | None = Field(default=None, max_length=100)


class TechnicianUpdate(ORMModel):
    employee_code: str | None = Field(default=None, min_length=2, max_length=30)
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    skill: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class TechnicianOut(ORMModel):
    id: int
    user_id: int
    employee_code: str
    full_name: str
    phone: str | None
    skill: str | None
    is_active: bool
    created_at: datetime


class AssignmentCreate(ORMModel):
    request_id: int = Field(gt=0)
    technician_id: int = Field(gt=0)
    assigned_by: int | None = None
    note: str | None = Field(default=None, max_length=1000)


class ReassignCreate(ORMModel):
    technician_id: int = Field(gt=0)
    actor_id: int | None = None
    note: str | None = Field(default=None, max_length=1000)


class AssignmentOut(ORMModel):
    id: int
    request_id: int
    technician_id: int
    assignment_status: str
    assigned_by: int | None
    assigned_at: datetime
    accepted_at: datetime | None
    completed_at: datetime | None
    note: str | None
    created_at: datetime
    updated_at: datetime
    technician: TechnicianOut | None = None


class AssignmentHistoryOut(ORMModel):
    id: int
    assignment_id: int
    request_id: int
    technician_id: int
    action: str
    note: str | None
    actor_id: int | None
    created_at: datetime
