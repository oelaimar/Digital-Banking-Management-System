from abc import ABC, abstractmethod

from app.assignments.schemas import AssignmentRead

class AssignmentService(ABC):
    @abstractmethod
    def assign(self, client_id: int, manager_id: int) -> AssignmentRead: ...
    