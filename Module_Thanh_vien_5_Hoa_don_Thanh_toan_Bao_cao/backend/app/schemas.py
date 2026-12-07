from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict

PaymentMethod=Literal["CASH","BANK_TRANSFER"]

class InvoiceCreate(BaseModel):
    service_order_id:int
    note:Optional[str]=None

class PaymentCreate(BaseModel):
    amount:Decimal=Field(gt=0,decimal_places=2)
    method:PaymentMethod
    reference_no:Optional[str]=None
    received_by:str="staff"
    note:Optional[str]=None

class CashReconciliationCreate(BaseModel):
    reconciliation_date:date
    actual_amount:Decimal=Field(ge=0,decimal_places=2)
    note:Optional[str]=None
    created_by:str="accountant"

class InvoiceOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int
    invoice_code:str
    service_order_id:int
    order_code:str
    customer_id:int
    customer_name:str
    customer_type:str
    organization_name:Optional[str]
    labor_amount:Decimal
    parts_amount:Decimal
    other_amount:Decimal
    total_amount:Decimal
    paid_amount:Decimal
    remaining_amount:Decimal
    status:str
    note:Optional[str]
    created_at:datetime

class PaymentOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int
    payment_code:str
    invoice_id:int
    amount:Decimal
    method:str
    status:str
    reference_no:Optional[str]
    received_by:str
    confirmed_at:Optional[datetime]
    note:Optional[str]
    created_at:datetime
