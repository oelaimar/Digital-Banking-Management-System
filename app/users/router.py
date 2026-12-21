from typing import Annotated

from fastapi import APIRouter, Depends, status, Query

from app.auth.dependencies import get_current_user, require_roles
from app.users.dependencies import get_user_service
from app.users.models import RoleName
from app.users.schemas import UserCreate, UserRead, UserFilters
from app.users.service import UserService
from app.core.pagination import Page, PaginationParams

router = APIRouter(prefix="/users", tags=["Users"], dependencies=[Depends(require_roles(RoleName.ADMIN))])

@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, service: UserService = Depends(get_user_service)) -> UserRead:
    return service.create_user(data)

@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, service: UserService = Depends(get_user_service)) -> UserRead:
    return service.get_user(user_id)

@router.patch("/{user_id}/block", response_model=UserRead)
def block_user(
    user_id: int,
    current_user: UserRead = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserRead:
    return service.block_user(user_id, current_user.id)

@router.patch("/{user_id}/unblock", response_model=UserRead)
def unblock_user(
    user_id: int, service: UserService = Depends(get_user_service)
) -> UserRead:
    return service.unblock_user(user_id)

@router.get("", response_model=Page[UserRead])
def list_users(
    filters: Annotated[UserFilters, Query()],
    params: PaginationParams = Depends(),
    service: UserService = Depends(get_user_service),
) -> Page[UserRead]:
    return service.list_users(filters, params)