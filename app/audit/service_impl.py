from app.audit.models import AuditLog
from app.audit.repository import AuditLogRepository
from app.audit.service import AuditService
from app.core.pagination import PaginationParams

class AuditServiceImpl(AuditService):
    def __init__(self, repository: AuditLogRepository):
        self._repository = repository

    def record(self, user_id, action, entity_type, entity_id, details=None):
        # flush only: the caller's commit saves the log with the operation
        self._repository.add(
            AuditLog(user_id=user_id, action=action, entity_type=entity_type,
                     entity_id=entity_id, details=details)
        )

    def list_logs(self, params: PaginationParams):
        return self._repository.list_all(params)