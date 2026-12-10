from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.database import create_tables, SessionLocal
from app.models import Account
from app.auth import hash_password
from sqlalchemy import select


def seed_accounts() -> None:
    demo_accounts = [
        ("admin", "Admin123!", "Quan Tri Vien", "admin"),
        ("truongkt", "Truong123!", "Truong Ky Thuat", "technical_lead"),
        ("kythuat1", "Kythuat123!", "Ky Thuat Vien 1", "technician"),
    ]
    db = SessionLocal()
    try:
        for username, password, full_name, role in demo_accounts:
            account = db.scalar(select(Account).where(Account.username == username))
            if account is None:
                db.add(Account(
                    username=username,
                    password_hash=hash_password(password),
                    full_name=full_name,
                    role=role,
                    is_active=1,
                ))
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    seed_accounts()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "module": "member-3"}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host=settings.api_host, port=settings.api_port, reload=settings.app_env == "development")
