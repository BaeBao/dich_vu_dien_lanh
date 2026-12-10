import os
from pathlib import Path
from typing import Generator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from .app.database import get_db
from .app.main import app
from .demo_data import initialize_demo_database


DEMO_ROLE = os.getenv("TECHNICAL_SERVICE_DEMO_ROLE", "technician").strip()
if DEMO_ROLE not in {"technician", "technical_lead"}:
    raise ValueError(
        "TECHNICAL_SERVICE_DEMO_ROLE phải là technician hoặc technical_lead"
    )

DEMO_DATABASE_PATH = Path(__file__).resolve().parent.parent / "technical_service_demo.sqlite3"
demo_engine = create_engine(
    URL.create("sqlite", database=str(DEMO_DATABASE_PATH)),
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)


def get_demo_db() -> Generator[Session, None, None]:
    with Session(demo_engine) as session:
        yield session


app.dependency_overrides[get_db] = get_demo_db


@app.on_event("startup")
def prepare_standalone_demo() -> None:
    initialize_demo_database(demo_engine)


@app.middleware("http")
async def standalone_demo_auth(request: Request, call_next):
    actor_id = 101 if DEMO_ROLE == "technician" else 201
    request.state.current_user = {
        "id": actor_id,
        "role": DEMO_ROLE,
        "team_id": 7,
    }
    return await call_next(request)
