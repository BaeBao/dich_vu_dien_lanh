from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WorkOrderItem:
    id: int
    order_code: str
    customer_name: str
    device_name: str
    service_type: str
    status: str
    appointment_at: str | None
    request_description: str
    service_address: str

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "WorkOrderItem":
        return cls(
            id=int(payload["id"]),
            order_code=str(payload["order_code"]),
            customer_name=str(payload["customer_name"]),
            device_name=str(payload["device_name"]),
            service_type=str(payload["service_type"]),
            status=str(payload["status"]),
            appointment_at=payload.get("appointment_at"),
            request_description=str(payload["request_description"]),
            service_address=str(payload["service_address"]),
        )


@dataclass(frozen=True)
class ServiceHistoryItem:
    id: int
    work_order_id: int
    customer_id: int
    device_id: int
    service_type: str
    technician_id: int | None
    event_type: str
    summary: str
    occurred_at: str

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "ServiceHistoryItem":
        technician_id = payload.get("technician_id")
        return cls(
            id=int(payload["id"]),
            work_order_id=int(payload["work_order_id"]),
            customer_id=int(payload["customer_id"]),
            device_id=int(payload["device_id"]),
            service_type=str(payload["service_type"]),
            technician_id=int(technician_id) if technician_id is not None else None,
            event_type=str(payload["event_type"]),
            summary=str(payload["summary"]),
            occurred_at=str(payload["occurred_at"]),
        )
