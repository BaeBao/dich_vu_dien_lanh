from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator


class WorkOrderStatus(str, Enum):
    ASSIGNED = "ASSIGNED"
    ACCEPTED = "ACCEPTED"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    REWORK_REQUIRED = "REWORK_REQUIRED"
    COMPLETED = "COMPLETED"


class ReviewAction(str, Enum):
    APPROVE = "APPROVE"
    REQUEST_REWORK = "REQUEST_REWORK"


class AssignmentRead(BaseModel):
    technician_id: int
    assigned_at: datetime
    model_config = ConfigDict(from_attributes=True)


class WorkOrderRead(BaseModel):
    id: int
    order_code: str
    customer_id: int
    customer_name: str
    customer_phone: Optional[str] = None
    device_id: int
    device_name: str
    device_brand: Optional[str] = None
    device_model: Optional[str] = None
    device_serial_number: Optional[str] = None
    service_type: str
    request_description: str
    service_address: str
    appointment_at: Optional[datetime] = None
    status: WorkOrderStatus
    equipment_condition: Optional[str] = None
    fault_cause: Optional[str] = None
    inspection_result: Optional[str] = None
    repair_plan: Optional[str] = None
    work_performed: Optional[str] = None
    final_result: Optional[str] = None
    issue_notes: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    technicians: list[AssignmentRead]
    model_config = ConfigDict(from_attributes=True)


class WorkLogCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    step_result: Optional[str] = Field(default=None, max_length=10000)
    image_before_url: Optional[str] = Field(default=None, max_length=500)
    image_after_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("content", "step_result")
    @classmethod
    def trim_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value

    @model_validator(mode="after")
    def content_not_blank(self) -> "WorkLogCreate":
        if not self.content:
            raise ValueError("Nội dung nhật ký không được để trống")
        return self


class WorkLogRead(WorkLogCreate):
    id: int
    work_order_id: int
    technician_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProgressUpdate(BaseModel):
    equipment_condition: Optional[str] = Field(default=None, max_length=10000)
    fault_cause: Optional[str] = Field(default=None, max_length=10000)
    inspection_result: Optional[str] = Field(default=None, max_length=10000)
    repair_plan: Optional[str] = Field(default=None, max_length=10000)
    work_performed: Optional[str] = Field(default=None, max_length=10000)
    issue_notes: Optional[str] = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def require_a_change(self) -> "ProgressUpdate":
        if not self.model_fields_set:
            raise ValueError("Phải nhập ít nhất một trường tiến độ")
        return self


class MaterialRead(BaseModel):
    id: int
    code: str
    name: str
    unit: str
    stock_quantity: Decimal
    unit_price: Optional[Decimal] = None
    model_config = ConfigDict(from_attributes=True)


class MaterialUsageCreate(BaseModel):
    material_id: int = Field(gt=0)
    quantity: Decimal

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value: Decimal) -> Decimal:
        if not value.is_finite() or value <= 0:
            raise ValueError("Số lượng phải là số dương")
        return value


class WorkOrderMaterialRead(BaseModel):
    id: int
    work_order_id: int
    material_id: int
    technician_id: int
    quantity: Decimal
    unit_price_at_use: Optional[Decimal] = None
    used_at: datetime
    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def total_cost(self) -> Optional[Decimal]:
        if self.unit_price_at_use is None:
            return None
        return self.quantity * self.unit_price_at_use


class SubmitResult(BaseModel):
    final_result: str = Field(min_length=1, max_length=10000)

    @field_validator("final_result")
    @classmethod
    def trim_result(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Kết quả cuối không được để trống")
        return value


class ReviewRequest(BaseModel):
    action: ReviewAction
    note: str = Field(min_length=1, max_length=10000)

    @field_validator("note")
    @classmethod
    def trim_note(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Ghi chú kiểm tra không được để trống")
        return value


class ServiceHistoryRead(BaseModel):
    id: int
    work_order_id: int
    customer_id: int
    device_id: int
    service_type: str
    actor_id: int
    technician_id: Optional[int] = None
    event_type: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    summary: str
    occurred_at: datetime
    model_config = ConfigDict(from_attributes=True)
