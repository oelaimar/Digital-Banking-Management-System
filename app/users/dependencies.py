from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.users.repository import UserRepository
from app.users.service import UserService
from app.users.service_impl import UserServiceImpl
from app.users.exceptions import UserNotFoundError
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserRead

def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)

def get_user_service(db: Session = Depends(get_db), repository: UserRepository = Depends(get_user_repository)) -> UserService:
    return UserServiceImpl(db, repository)

def get_current_user(
    x_user_id: int | None = Header(default=None),
    service: UserService = Depends(get_user_service),
) -> UserRead:
    if x_user_id is None:
        raise UnauthorizedError("Missing X-User-Id header")
    try:
        user = service.get_user(x_user_id)
    except UserNotFoundError:
        raise UnauthorizedError("Unknow user")
    if user.status == UserStatus.BLOCKED:
        raise ForbiddenError("This user is blocked")
    return user

def require_roles(*roles: RoleName):
    def checker(current_user: UserRead = Depends(get_current_user)) -> UserRead:
        if current_user.role not in roles:
            raise ForbiddenError("You do not have permission for this action")
        return current_user
    
    return checker