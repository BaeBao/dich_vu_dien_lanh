from fastapi import FastAPI
from sqlalchemy import select
from .database import Base,engine,SessionLocal
from . import models
from .routers import router

app=FastAPI(title="Dien Lanh – Billing API",
    description="Module Thành viên 5: hóa đơn, thanh toán, đối soát và báo cáo.",version="1.0.0")
app.include_router(router)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    # Seed demo chỉ dành cho chạy độc lập; xóa/thay bằng adapter khi tích hợp.
    with SessionLocal() as db:
        if db.scalar(select(models.ServiceOrderRef.id).limit(1)) is None:
            db.add_all([
                models.ServiceOrderRef(order_code="DV-DEMO-001",customer_id=1,customer_name="Nguyễn Văn An",
                    customer_type="PERSONAL",status="COMPLETED",acceptance_confirmed=True,
                    approved_quote_amount=1500000,labor_amount=700000,parts_amount=650000,other_amount=100000),
                models.ServiceOrderRef(order_code="DV-DEMO-002",customer_id=2,customer_name="Công ty ABC",
                    customer_type="ORGANIZATION",organization_name="Công ty ABC",status="COMPLETED",
                    acceptance_confirmed=True,approved_quote_amount=3200000,labor_amount=1200000,
                    parts_amount=1800000,other_amount=200000),
                models.ServiceOrderRef(order_code="DV-DEMO-003",customer_id=3,customer_name="Trần Thị Bình",
                    customer_type="PERSONAL",status="IN_PROGRESS",acceptance_confirmed=False,
                    approved_quote_amount=900000,labor_amount=500000,parts_amount=350000,other_amount=50000)
            ])
            db.commit()

@app.get("/health")
def health():
    return {"status":"ok","module":"member-5-billing"}
