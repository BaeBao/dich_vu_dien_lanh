from datetime import datetime,time,timedelta,date
from decimal import Decimal
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from fastapi import HTTPException
from .models import ServiceOrderRef,Invoice,Payment,CashReconciliation

ZERO=Decimal("0.00")

def code(prefix,pk):
    return f"{prefix}{datetime.now():%y%m%d}{pk:05d}"

def eligible_order(db:Session,order_id:int):
    order=db.get(ServiceOrderRef,order_id)
    if not order: raise HTTPException(404,"Không tìm thấy đơn dịch vụ.")
    if order.status!="COMPLETED" or not order.acceptance_confirmed:
        raise HTTPException(400,"Chỉ lập hóa đơn khi đơn đã hoàn thành kỹ thuật và được khách nghiệm thu.")
    if db.scalar(select(Invoice.id).where(Invoice.service_order_id==order_id)):
        raise HTTPException(409,"Đơn dịch vụ này đã được lập hóa đơn.")
    return order

def recalculate(db,invoice):
    value=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
        Payment.invoice_id==invoice.id,Payment.status=="CONFIRMED")) or 0
    paid=Decimal(str(value)).quantize(Decimal("0.01"))
    total=Decimal(str(invoice.total_amount)).quantize(Decimal("0.01"))
    invoice.paid_amount=min(paid,total)
    invoice.remaining_amount=max(total-paid,ZERO)
    invoice.status="PAID" if invoice.remaining_amount==ZERO else ("PARTIAL" if invoice.paid_amount>ZERO else "UNPAID")
    db.add(invoice); db.flush()
    return invoice

def create_invoice(db,order_id,note):
    o=eligible_order(db,order_id)
    labor,parts,other=map(lambda x:Decimal(str(x or 0)),[o.labor_amount,o.parts_amount,o.other_amount])
    total=labor+parts+other
    approved=Decimal(str(o.approved_quote_amount or 0))
    if total<=ZERO: raise HTTPException(400,"Tổng chi phí phải lớn hơn 0.")
    if approved>ZERO and total>approved: raise HTTPException(400,"Tổng chi phí vượt báo giá đã được khách chấp thuận.")
    row=Invoice(invoice_code="TEMP",service_order_id=o.id,order_code=o.order_code,
        customer_id=o.customer_id,customer_name=o.customer_name,customer_type=o.customer_type,
        organization_name=o.organization_name,labor_amount=labor,parts_amount=parts,
        other_amount=other,total_amount=total,paid_amount=ZERO,remaining_amount=total,status="UNPAID",note=note)
    db.add(row); db.flush(); row.invoice_code=code("HD",row.id)
    db.commit(); db.refresh(row); return row

def add_payment(db,invoice_id,payload):
    # Serialize payment creation for an invoice so parallel requests cannot
    # reserve more than its outstanding balance (MySQL honors FOR UPDATE).
    inv=db.scalar(select(Invoice).where(Invoice.id==invoice_id).with_for_update())
    if not inv: raise HTTPException(404,"Không tìm thấy hóa đơn.")
    recalculate(db,inv)
    amount=Decimal(str(payload.amount)).quantize(Decimal("0.01"))
    if amount<=ZERO: raise HTTPException(400,"Số tiền phải lớn hơn 0.")
    pending=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
        Payment.invoice_id==invoice_id,Payment.status=="PENDING")) or 0
    available=max(inv.remaining_amount-Decimal(str(pending)),ZERO)
    if amount>available: raise HTTPException(400,"Số tiền vượt số dư chưa thanh toán hoặc đã được khoản chờ khác giữ.")
    if payload.method=="BANK_TRANSFER" and not payload.reference_no:
        raise HTTPException(400,"Chuyển khoản cần mã tham chiếu giao dịch để đối chiếu.")
    row=Payment(payment_code="TEMP",invoice_id=invoice_id,amount=amount,method=payload.method,
        status="PENDING",reference_no=payload.reference_no,received_by=payload.received_by,note=payload.note)
    db.add(row); db.flush(); row.payment_code=code("TT",row.id)
    db.commit(); db.refresh(row); return row

def confirm_payment(db,payment_id):
    p=db.get(Payment,payment_id)
    if not p: raise HTTPException(404,"Không tìm thấy giao dịch.")
    if p.status!="PENDING": raise HTTPException(400,"Chỉ giao dịch PENDING mới được xác nhận.")
    inv=db.scalar(select(Invoice).where(Invoice.id==p.invoice_id).with_for_update()); recalculate(db,inv)
    if Decimal(str(p.amount))>inv.remaining_amount:
        raise HTTPException(409,"Khoản thu vượt số tiền còn phải thu, cần kiểm tra lại.")
    p.status="CONFIRMED"; p.confirmed_at=datetime.utcnow()
    db.add(p); db.flush(); recalculate(db,inv)
    db.commit(); db.refresh(p); return p

def fail_payment(db,payment_id,reason):
    p=db.get(Payment,payment_id)
    if not p: raise HTTPException(404,"Không tìm thấy giao dịch.")
    if p.status!="PENDING": raise HTTPException(400,"Chỉ giao dịch PENDING mới được đánh dấu thất bại.")
    p.status="FAILED"
    if reason: p.note=reason
    db.commit(); db.refresh(p); return p

def summary(db,from_date:date,to_date:date):
    if from_date>to_date: raise HTTPException(400,"Từ ngày không được lớn hơn đến ngày.")
    start=datetime.combine(from_date,time.min); end=datetime.combine(to_date+timedelta(days=1),time.min)
    invoices=db.scalars(select(Invoice).where(Invoice.created_at>=start,Invoice.created_at<end)).all()
    def collected(method):
        v=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
            Payment.status=="CONFIRMED",Payment.method==method,
            Payment.confirmed_at>=start,Payment.confirmed_at<end)) or 0
        return Decimal(str(v))
    open_invoices=db.scalars(select(Invoice).where(Invoice.status.in_(["UNPAID","PARTIAL"]))).all()
    debt=ZERO
    for invoice in open_invoices:
        paid=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
            Payment.invoice_id==invoice.id,Payment.status=="CONFIRMED")) or 0
        debt+=max(Decimal(str(invoice.total_amount))-Decimal(str(paid)),ZERO)
    cash,bank=collected("CASH"),collected("BANK_TRANSFER")
    return {"from_date":from_date,"to_date":to_date,"invoice_count":len(invoices),
        "invoice_value":sum((Decimal(str(i.total_amount)) for i in invoices),ZERO),
        "cash_collected":cash,"bank_collected":bank,"total_collected":cash+bank,
        "outstanding_debt":Decimal(str(debt))}

def cash_reconcile(db,payload):
    start=datetime.combine(payload.reconciliation_date,time.min); end=start+timedelta(days=1)
    val=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
        Payment.status=="CONFIRMED",Payment.method=="CASH",
        Payment.confirmed_at>=start,Payment.confirmed_at<end)) or 0
    system=Decimal(str(val)).quantize(Decimal("0.01"))
    actual=Decimal(str(payload.actual_amount)).quantize(Decimal("0.01"))
    diff=actual-system
    if db.scalar(select(CashReconciliation.id).where(CashReconciliation.reconciliation_date==payload.reconciliation_date)):
        raise HTTPException(409,"Ngày này đã được đối soát.")
    row=CashReconciliation(reconciliation_date=payload.reconciliation_date,system_amount=system,
        actual_amount=actual,difference_amount=diff,status="MATCH" if diff==ZERO else "DIFFERENCE",
        note=payload.note,created_by=payload.created_by)
    db.add(row); db.commit(); db.refresh(row); return row

def debts(db):
    rows=db.scalars(select(Invoice).where(Invoice.customer_type=="ORGANIZATION")
        .order_by(Invoice.organization_name,Invoice.created_at)).all()
    grouped={}
    for i in rows:
        name=i.organization_name or i.customer_name
        # Derive debt from confirmed payments, never from potentially stale
        # cached invoice totals.
        confirmed=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(
            Payment.invoice_id==i.id,Payment.status=="CONFIRMED")) or 0
        paid=min(Decimal(str(confirmed)),Decimal(str(i.total_amount)))
        remaining=max(Decimal(str(i.total_amount))-paid,ZERO)
        if remaining==ZERO:
            continue
        key=(i.customer_id,name)
        g=grouped.setdefault(key,{"organization_name":name,"invoice_count":0,"total_debt":ZERO,"invoices":[]})
        g["invoice_count"]+=1; g["total_debt"]+=remaining
        g["invoices"].append({"invoice_code":i.invoice_code,"order_code":i.order_code,
            "total_amount":str(i.total_amount),"paid_amount":str(paid),
            "remaining_amount":str(remaining),
            "status":"PAID" if remaining==ZERO else ("PARTIAL" if paid>ZERO else "UNPAID")})
    return list(grouped.values())
