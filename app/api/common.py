from typing import Any

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def validate_string_length(
    value: str | None,
    field_name: str,
    min_length: int = 0,
    max_length: int | None = None,
) -> None:
    if value is None:
        return
    if len(value) < min_length or (
        max_length is not None and len(value) > max_length
    ):
        if max_length is None:
            constraint = f"at least {min_length} characters"
        elif min_length == 0:
            constraint = f"at most {max_length} characters"
        else:
            constraint = f"between {min_length} and {max_length} characters"
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} must contain {constraint}",
        )


def audit(
    db: Session,
    actor_id: int,
    entity_type: str,
    entity_id: int,
    action: str,
    payload: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            payload=jsonable_encoder(payload) if payload is not None else None,
        )
    )
