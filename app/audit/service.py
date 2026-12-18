from abc import ABC, abstractmethod

from app.audit.models import AuditLog
from app.core.pagination import PaginationParams

class AuditService(ABC):
    @abstractmethod
    def record(self, user_id: int, action: str, entity_type: str, entity_id: int, details: str | None = None) -> None: ...
    
    @abstractmethod
    def list_logs(self, params: PaginationParams) -> tuple[list[AuditLog], int]: ...