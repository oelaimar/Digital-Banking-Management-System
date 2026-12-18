from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.audit.repository import AuditLogRepository
from app.audit.service import AuditService
from app.audit.service_impl import AuditServiceImpl
from app.core.database import get_db

def get_audit_service(db: Annotated[Session, Depends(get_db)]) -> AuditService:
    return AuditServiceImpl(AuditLogRepository(db))
