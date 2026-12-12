from typing import Any, Dict, Optional
from fastapi import Request
from sqlalchemy.orm import Session
from src.models.system import AuditLog


def log_audit(
    db: Session,
    action: str,
    resource: str,
    user_id: Optional[int] = None,
    request: Optional[Request] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Persist an audit trail entry for key user/system actions."""
    try:
        ip_address = None
        if request is not None and request.client is not None:
            ip_address = request.client.host
        entry = AuditLog(
            user_id=user_id,
            action=action,
            resource=resource,
            ip_address=ip_address,
            details=details or {},
        )
        db.add(entry)
        db.commit()
    except Exception:
        db.rollback()
