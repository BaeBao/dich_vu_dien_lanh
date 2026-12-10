import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.requests import Request

from .routers import router


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Dịch vụ kỹ thuật - Thành viên 4",
    version="1.0.0",
)
app.include_router(router)


@app.exception_handler(OperationalError)
async def database_unavailable(
    request: Request, error: OperationalError
) -> JSONResponse:
    logger.error("Database không khả dụng: %s", error)
    return JSONResponse(
        503,
        {"detail": "Database không kết nối được; vui lòng thử lại"},
    )
