import uuid

from app.config import settings
from app.errors import AppError


CONFERENCE_NAMESPACE = uuid.UUID("8c8d0fc9-a6b3-4d78-a8e7-215633f70f5f")


def create_conference_link(slot_id, user_id) -> str:
    if settings.conference_service_fail:
        raise AppError(503, "CONFERENCE_SERVICE_UNAVAILABLE", "conference service is unavailable")

    conference_id = uuid.uuid5(CONFERENCE_NAMESPACE, f"{slot_id}:{user_id}")
    return f"{settings.conference_link_base_url}/{conference_id}"
