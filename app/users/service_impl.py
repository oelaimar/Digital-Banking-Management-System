from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.users.exceptions import (
    EmailAlreadyExistsError,
    RoleNotFoundError,
    UserNotFoundError
)
from app.users.mapper import to_user_read
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserRead
from app.users.service import UserService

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