from client.api import TechnicalServiceApi
from client.views import TechnicalServiceWindow


def create_technical_service_window(
    api: TechnicalServiceApi,
    actor_role: str,
) -> TechnicalServiceWindow:
    return TechnicalServiceWindow(api=api, actor_role=actor_role)
