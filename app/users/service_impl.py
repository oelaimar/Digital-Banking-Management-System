from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.users.exceptions import (
    EmailAlreadyExistsError,
    RoleNotFoundError,
    UserNotFoundError,
    InvalidUserOperationError,
    UserStatusConflictError
)
from app.users.mapper import to_user_read
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserRead, UserFilters
from app.users.service import UserService
from app.users.models import UserStatus
from app.core.pagination import Page, PaginationParams
from app.core.security import hash_password

class UserServiceImpl(UserService):
    def __init__(self, db: Session, repository: UserRepository) -> None:
        self._db = db
        self._repository = repository
        
    def create_user(self, data: UserCreate) -> UserRead:
        email = data.email.lower()
        if self._repository.get_by_email(email):
            raise EmailAlreadyExistsError("Email already is use")

        role = self._repository.get_role_by_name(data.role)
        if role is None:
            raise RoleNotFoundError("Role not found")
        
        user = User(
            first_name=data.first_name,
            last_name=data.last_name,
            email=email,
            password_hash=hash_password(data.password),
            role=role,
        )
        try:
            self._repository.add(user)
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise EmailAlreadyExistsError("Email already is use")
        return to_user_read(user)
    
    def get_user(self, user_id: int) -> UserRead:
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("User not found")
        return to_user_read(user)
    
    def block_user(self, user_id: int, acting_user_id: int) -> UserRead:
        if user_id == acting_user_id:
            raise InvalidUserOperationError("You cannot block yourself")
        return self._set_status(user_id, UserStatus.BLOCKED)

    def unblock_user(self, user_id: int) -> UserRead:
        return self._set_status(user_id, UserStatus.ACTIVE)

    def _set_status(self, user_id: int, status: UserStatus) -> UserRead:
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("User not found")
        if user.status == status:
            raise UserStatusConflictError(f"User is already {status.value.lower()}")
        user.status = status
        self._repository.save(user)
        self._db.commit()
        return to_user_read(user) 
    
    def list_users(self, filters: UserFilters, params: PaginationParams) -> Page[UserRead]:
        users, total = self._repository.search(
            q=filters.q,
            role=filters.role,
            status=filters.status,
            sort_by=filters.sort_by,
            order=filters.order,
            offset=params.offset,
            limit=params.size
        )
        return Page.create([to_user_read(user) for user in users], total, params)
    
    def get_users_by_ids(self, ids: list[int]) -> list[UserRead]:
        by_id = {u.id: u for u in self._repository.get_by_ids(ids)}
        return [to_user_read(by_id[i]) for i in ids if i in by_id]
    
    def find_by_email(self, email: str) -> User | None:
        return self._repository.get_by_email(email.lower())
    
    def find_by_id(self, user_id: int) -> User | None:
        return self._repository.get_by_id(user_id)