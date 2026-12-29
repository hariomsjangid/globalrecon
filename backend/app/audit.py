from sqlalchemy.orm import Session
from .models import AuditEvent


def append_audit(db: Session, tenant_id: str, entity_type: str, entity_id: str, action: str, payload: dict | None = None, actor: str = "system"):
    db.add(AuditEvent(
        tenant_id=tenant_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        payload=payload or {},
        actor=actor,
    ))
