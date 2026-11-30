import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.models import AuditLog

logger = logging.getLogger("kisanq.audit")

async def log_audit(
    db: AsyncSession,
    action: str,
    entity_type: str,
    entity_id: str,
    details: Any = None,
    user_id: str = "system",
    ip_address: str = "127.0.0.1",
) -> AuditLog | None:
    if isinstance(details, (dict, list)):
        details_str = json.dumps(details, ensure_ascii=False)
    else:
        details_str = str(details) if details is not None else ""

    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details_str,
        ip_address=ip_address,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(entry)
    try:
        await db.commit()
        await db.refresh(entry)
        return entry
    except Exception:
        await db.rollback()
        logger.exception("Failed to write audit log action=%s entity=%s:%s", action, entity_type, entity_id)
        return None
