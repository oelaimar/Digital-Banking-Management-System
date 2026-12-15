from fastapi import APIRouter, Depends, status

from app.users.dependencies import get_user_service, require_roles
from app.users.models import RoleName
from app.users.schemas import UserCreate, UserRead
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"], dependencies=[Depends(require_roles(RoleName.ADMIN))])

@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, service: UserService = Depends(get_user_service)) -> UserRead:
    return service.create_user(data)

@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, service: UserService = Depends(get_user_service)) -> UserRead:
    return service.get_user(user_id)