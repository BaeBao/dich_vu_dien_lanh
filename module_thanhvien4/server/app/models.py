from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    technical_team_id: Mapped[int | None] = mapped_column(Integer, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    customer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    customer_phone: Mapped[str | None] = mapped_column(String(30))
    device_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    device_name: Mapped[str] = mapped_column(String(150), nullable=False)
    device_brand: Mapped[str | None] = mapped_column(String(100))
    device_model: Mapped[str | None] = mapped_column(String(100))
    device_serial_number: Mapped[str | None] = mapped_column(String(100))
    service_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    request_description: Mapped[str] = mapped_column(Text, nullable=False)
    service_address: Mapped[str] = mapped_column(String(255), nullable=False)
    appointment_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ASSIGNED", index=True)
    equipment_condition: Mapped[str | None] = mapped_column(Text)
    fault_cause: Mapped[str | None] = mapped_column(Text)
    inspection_result: Mapped[str | None] = mapped_column(Text)
    repair_plan: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str | None] = mapped_column(Text)
    final_result: Mapped[str | None] = mapped_column(Text)
    issue_notes: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    technicians: Mapped[list["WorkOrderTechnician"]] = relationship(
        back_populates="work_order", cascade="all, delete-orphan"
    )
    logs: Mapped[list["WorkLog"]] = relationship(back_populates="work_order")
    materials: Mapped[list["WorkOrderMaterial"]] = relationship(back_populates="work_order")


class WorkOrderTechnician(Base):
    """Work-order assignment mapping supplied by the shared database contract."""

    __tablename__ = "work_order_technicians"
    __table_args__ = (
        UniqueConstraint("work_order_id", "technician_id", name="uq_work_order_technician"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(
        ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    technician_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    work_order: Mapped[WorkOrder] = relationship(back_populates="technicians")


class WorkLog(Base):
    __tablename__ = "work_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(
        ForeignKey("work_orders.id"), nullable=False, index=True
    )
    technician_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    step_result: Mapped[str | None] = mapped_column(Text)
    image_before_url: Mapped[str | None] = mapped_column(String(500))
    image_after_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
    work_order: Mapped[WorkOrder] = relationship(back_populates="logs")


class Material(Base):
    __tablename__ = "materials"
    __table_args__ = (
        CheckConstraint("stock_quantity >= 0", name="ck_material_stock_nonnegative"),
        CheckConstraint("unit_price IS NULL OR unit_price >= 0", name="ck_material_price_nonnegative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3), nullable=False, default=Decimal("0")
    )
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    usages: Mapped[list["WorkOrderMaterial"]] = relationship(back_populates="material")


class WorkOrderMaterial(Base):
    __tablename__ = "work_order_materials"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_work_order_material_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(
        ForeignKey("work_orders.id"), nullable=False, index=True
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id"), nullable=False, index=True
    )
    technician_id: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit_price_at_use: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    used_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    work_order: Mapped[WorkOrder] = relationship(back_populates="materials")
    material: Mapped[Material] = relationship(back_populates="usages")


class ServiceHistory(Base):
    __tablename__ = "service_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    work_order_id: Mapped[int] = mapped_column(
        ForeignKey("work_orders.id"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    device_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    service_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    technician_id: Mapped[int | None] = mapped_column(Integer, index=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(30))
    new_status: Mapped[str | None] = mapped_column(String(30))
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
