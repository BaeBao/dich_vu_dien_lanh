from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request


TECHNICIAN = "technician"
TECHNICAL_LEAD = "technical_lead"
MANAGER = "manager"
ADMIN = "admin"


@dataclass(frozen=True)
class Actor:
    id: int
    role: str
    team_id: int | None = None


def get_current_actor(request: Request) -> Actor:
    user: Any = getattr(request.state, "current_user", None)
    if user is None:
        raise HTTPException(401, "Thiếu thông tin xác thực từ hệ thống dùng chung")
    if isinstance(user, Mapping):
        user_id = user.get("id")
        role = user.get("role")
        team_id = user.get("team_id")
    else:
        user_id = getattr(user, "id", None)
        role = getattr(user, "role", None)
        team_id = getattr(user, "team_id", None)
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise HTTPException(401, "Thông tin người dùng xác thực không hợp lệ")
    if not isinstance(role, str) or not role:
        raise HTTPException(401, "Thông tin vai trò xác thực không hợp lệ")
    if team_id is not None and (
        isinstance(team_id, bool) or not isinstance(team_id, int) or team_id <= 0
    ):
        raise HTTPException(401, "Thông tin phạm vi nhóm không hợp lệ")
    return Actor(user_id, role, team_id)


def require_role(actor: Actor, *roles: str) -> None:
    if actor.role not in roles:
        raise HTTPException(403, "Bạn không có quyền thực hiện thao tác này")
