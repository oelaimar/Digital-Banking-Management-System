from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.assignments.exceptions import (
    AssignmentAlreadyExistsError,
    InvalidAssignmentError,
    ClientNotAssignedError,
)
from app.core.pagination import Page, PaginationParams
from app.assignments.mapper import to_assignment_read
from app.assignments.models import Assignment
from app.assignments.repository import AssignmentRepository
from app.assignments.schemas import AssignmentRead
from app.assignments.service import AssignmentService
from app.users.models import RoleName, UserStatus
from app.users.service import UserService
from app.users.schemas import UserRead

class AssignmentServiceImpl(AssignmentService):
    def __init__(self, db: Session, repository: AssignmentRepository, user_service: UserService) -> None:
        self._db = db
        self._repository = repository
        self._user_service = user_service
        
    def assign(self, client_id: int, manager_id: int) -> AssignmentRead:
        client = self._user_service.get_user(client_id)
        manager = self._user_service.get_user(manager_id)
        
        if client.role != RoleName.CLIENT:
            raise InvalidAssignmentError("The user to assign must be a client")
        if manager.role != RoleName.MANAGER:
            raise InvalidAssignmentError("The target user must be a manager")
        if manager.status != UserStatus.ACTIVE:
            raise InvalidAssignmentError("A blocked manager cannot receive clients")
        
        assignment = self._repository.get_by_client(client_id)
        if assignment is None:
            assignment = Assignment(client_id=client_id, manager_id=manager_id)
        elif assignment.manager_id == manager_id:
            raise AssignmentAlreadyExistsError(
                "This client is already assigned to this manager"
            )
            
        else:
            assignment.manager_id = manager_id
            assignment.assigned_at = datetime.now(timezone.utc)
        
        try:
            self._repository.save(assignment)
            self._db.commit()
        
        except IntegrityError:
            self._db.rollback()
            raise AssignmentAlreadyExistsError("Assignment conflict, please retry")
        return to_assignment_read(assignment)
    
    def list_clients(self, manager_id: int, params: PaginationParams) -> Page[UserRead]:
        ids, total = self._repository.list_client_ids(manager_id, params)
        users = self._user_service.get_users_by_ids(ids)
        return Page.create(users, total, params)
    
    def get_client(self, manager_id: int, client_id: int) -> UserRead:
        if not self._repository.is_assigned(manager_id, client_id):
            raise ClientNotAssignedError()
        return self._user_service.get_user(client_id)
    
    def is_client_of_manager(self, manager_id: int, client_id: int) -> bool:
        return self._repository.is_assigned(manager_id, client_id)
    