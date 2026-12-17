from abc import ABC, abstractmethod

from app.assignments.schemas import AssignmentRead
from app.core.pagination import Page, PaginationParams
from app.users.schemas import UserRead

class AssignmentService(ABC):
    @abstractmethod
    def assign(self, client_id: int, manager_id: int) -> AssignmentRead: ...
    
    @abstractmethod
    def list_clients(self, manager_id: int, params: PaginationParams) -> Page[UserRead]: ...
    
    @abstractmethod
    def get_client(self, manager_id: int, client_id: int) -> UserRead: ...
    
    @abstractmethod
    def is_client_of_manager(self, manager_id: int, client_id: int) -> bool: ...