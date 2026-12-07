from datetime import date
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models import ServiceOrderRef,Invoice,Payment,CashReconciliation
from .schemas import InvoiceCreate,InvoiceOut,PaymentCreate,PaymentOut,CashReconciliationCreate
from .services import create_invoice,add_payment,confirm_payment,fail_payment,summary,cash_reconcile,debts

router=APIRouter(prefix="/api/v1/billing",tags=["Billing – Thành viên 5"])

@router.get("/eligible-orders")
def eligible_orders(db:Session=Depends(get_db)):
    orders=db.scalars(select(ServiceOrderRef).where(ServiceOrderRef.status=="COMPLETED",
        ServiceOrderRef.acceptance_confirmed==True).order_by(ServiceOrderRef.created_at.desc())).all()
    result=[]
    for o in orders:
        if not db.scalar(select(Invoice.id).where(Invoice.service_order_id==o.id)):
            result.append({"id":o.id,"order_code":o.order_code,"customer_name":o.customer_name,
                "organization_name":o.organization_name,
                "total_amount":str(o.labor_amount+o.parts_amount+o.other_amount)})
    return result

@router.get("/invoices",response_model=list[InvoiceOut])
def list_invoices(status:str|None=None,db:Session=Depends(get_db)):
    stmt=select(Invoice).order_by(Invoice.created_at.desc())
    if status:
        if status not in {"UNPAID","PARTIAL","PAID"}: raise HTTPException(400,"Trạng thái hóa đơn không hợp lệ.")
        stmt=stmt.where(Invoice.status==status)
    return db.scalars(stmt).all()

@router.post("/invoices",response_model=InvoiceOut,status_code=201)
def invoice_create(payload:InvoiceCreate,db:Session=Depends(get_db)):
    return create_invoice(db,payload.service_order_id,payload.note)

@router.get("/invoices/{invoice_id}",response_model=InvoiceOut)
def invoice_detail(invoice_id:int,db:Session=Depends(get_db)):
    row=db.get(Invoice,invoice_id)
    if not row: raise HTTPException(404,"Không tìm thấy hóa đơn.")
    return row

@router.get("/payments",response_model=list[PaymentOut])
def list_payments(status:str|None=None,db:Session=Depends(get_db)):
    stmt=select(Payment).order_by(Payment.created_at.desc())
    if status:
        if status not in {"PENDING","CONFIRMED","FAILED"}: raise HTTPException(400,"Trạng thái giao dịch không hợp lệ.")
        stmt=stmt.where(Payment.status==status)
    return db.scalars(stmt).all()

@router.post("/invoices/{invoice_id}/payments",response_model=PaymentOut,status_code=201)
def payment_create(invoice_id:int,payload:PaymentCreate,db:Session=Depends(get_db)):
    return add_payment(db,invoice_id,payload)

@router.post("/payments/{payment_id}/confirm",response_model=PaymentOut)
def payment_confirm(payment_id:int,db:Session=Depends(get_db)):
    return confirm_payment(db,payment_id)

@router.post("/payments/{payment_id}/fail",response_model=PaymentOut)
def payment_fail(payment_id:int,reason:str|None=Query(default=None),db:Session=Depends(get_db)):
    return fail_payment(db,payment_id,reason)

@router.get("/reports/summary")
def report_summary(from_date:date,to_date:date,db:Session=Depends(get_db)):
    return summary(db,from_date,to_date)

@router.get("/reports/debts")
def debt_report(db:Session=Depends(get_db)):
    return debts(db)

@router.post("/reconciliations/cash")
def reconcile(payload:CashReconciliationCreate,db:Session=Depends(get_db)):
    return cash_reconcile(db,payload)

@router.get("/reconciliations/cash")
def reconciliation_history(db:Session=Depends(get_db)):
    rows=db.scalars(select(CashReconciliation).order_by(CashReconciliation.reconciliation_date.desc())).all()
    return [{"id":r.id,"reconciliation_date":r.reconciliation_date,"system_amount":r.system_amount,
        "actual_amount":r.actual_amount,"difference_amount":r.difference_amount,"status":r.status,"note":r.note}
        for r in rows]
