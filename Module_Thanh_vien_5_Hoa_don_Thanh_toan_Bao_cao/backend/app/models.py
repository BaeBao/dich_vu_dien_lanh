from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import String,Integer,DateTime,Date,Numeric,Boolean,ForeignKey,Text,Index
from sqlalchemy.orm import Mapped,mapped_column,relationship
from .database import Base

class ServiceOrderRef(Base):
    # Adapter/demo only. Replace with shared service-order model when integrating.
    __tablename__="service_order_refs"
    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    order_code:Mapped[str]=mapped_column(String(30),unique=True,nullable=False)
    customer_id:Mapped[int]=mapped_column(Integer,nullable=False)
    customer_name:Mapped[str]=mapped_column(String(150),nullable=False)
    customer_type:Mapped[str]=mapped_column(String(20),default="PERSONAL")
    organization_name:Mapped[str|None]=mapped_column(String(180),nullable=True)
    status:Mapped[str]=mapped_column(String(30),default="COMPLETED")
    acceptance_confirmed:Mapped[bool]=mapped_column(Boolean,default=True)
    approved_quote_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    labor_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    parts_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    other_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

class Invoice(Base):
    __tablename__="billing_invoices"
    # One accepted service order can be billed only once, including concurrent requests.
    __table_args__=(Index("ix_invoice_order_id","service_order_id",unique=True),)
    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    invoice_code:Mapped[str]=mapped_column(String(30),unique=True,nullable=False,index=True)
    service_order_id:Mapped[int]=mapped_column(Integer,nullable=False)
    order_code:Mapped[str]=mapped_column(String(30),nullable=False)
    customer_id:Mapped[int]=mapped_column(Integer,nullable=False)
    customer_name:Mapped[str]=mapped_column(String(150),nullable=False)
    customer_type:Mapped[str]=mapped_column(String(20),default="PERSONAL")
    organization_name:Mapped[str|None]=mapped_column(String(180),nullable=True)
    labor_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    parts_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    other_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    total_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    paid_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=0)
    remaining_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    status:Mapped[str]=mapped_column(String(20),default="UNPAID")
    note:Mapped[str|None]=mapped_column(Text,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    payments:Mapped[list["Payment"]]=relationship(back_populates="invoice",cascade="all, delete-orphan")

class Payment(Base):
    __tablename__="billing_payments"
    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    payment_code:Mapped[str]=mapped_column(String(30),unique=True,nullable=False,index=True)
    invoice_id:Mapped[int]=mapped_column(ForeignKey("billing_invoices.id"),nullable=False)
    amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    method:Mapped[str]=mapped_column(String(20),nullable=False)
    status:Mapped[str]=mapped_column(String(20),default="PENDING")
    reference_no:Mapped[str|None]=mapped_column(String(100),nullable=True)
    received_by:Mapped[str]=mapped_column(String(100),default="staff")
    confirmed_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)
    note:Mapped[str|None]=mapped_column(Text,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    invoice:Mapped["Invoice"]=relationship(back_populates="payments")

class CashReconciliation(Base):
    __tablename__="cash_reconciliations"
    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    reconciliation_date:Mapped[date]=mapped_column(Date,unique=True,nullable=False)
    system_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    actual_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    difference_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),nullable=False)
    status:Mapped[str]=mapped_column(String(20),nullable=False)
    note:Mapped[str|None]=mapped_column(Text,nullable=True)
    created_by:Mapped[str]=mapped_column(String(100),default="accountant")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
