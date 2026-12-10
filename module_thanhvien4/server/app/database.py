import os
from functools import lru_cache
from typing import Generator

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL chưa được cấu hình")
    return create_engine(url, pool_pre_ping=True)


def get_db() -> Generator[Session, None, None]:
    try:
        engine = get_engine()
        session = Session(engine)
    except RuntimeError as error:
        raise HTTPException(503, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(503, "Không thể kết nối cơ sở dữ liệu") from error
    try:
        yield session
    finally:
        session.close()
