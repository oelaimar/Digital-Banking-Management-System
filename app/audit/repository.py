from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.core.pagination import PaginationParams

class AuditLogRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def add(self, log: AuditLog) -> AuditLog:
        self.db.add(log)
        self.db.refresh()
        return log
    
    def list_all(self, params: PaginationParams) -> tuple[list[AuditLog], int]:
        total = self.db.scalar(select(func.count(AuditLog.id))) or 0
        stmt = (
            select(AuditLog)
            .order_by(AuditLog.id.desc())
            .offset(params.offset)
            .limit(params.size)
        )
        return list(self.db.scalars(stmt).all()), total
    
    