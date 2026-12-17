from typing import Annotated
from fastapi import APIRouter, Depends, status

from app.accounts.dependencies import get_account_service
from app.accounts.schemas import AccountCreate, AccountRead
from app.accounts.service import AccountService
from app.users.dependencies import get_current_user, require_roles
from app.users.models import RoleName, User
from app.core.pagination import Page, PaginationParams

router = APIRouter(prefix="/accounts", tags=["Accounts"])

@router.post(
    "",
    response_model=AccountRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(RoleName.MANAGER, RoleName.ADMIN))],
)
def create_account(
    data: AccountCreate,
    current_user: User=Depends(get_current_user),
    service: AccountService=Depends(get_account_service),
):
    return service.create_account(current_user, data)

@router.get(
    "/me",
    response_model=Page[AccountRead],
    dependencies=[Depends(require_roles(RoleName.CLIENT))]
)
def lis_my_account(
    params: Annotated[PaginationParams, Depends()],
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    return service.list_my_accounts(current_user, params)

@router.get("/{account_id}", response_model=AccountRead)
def get_account(
    account_id: int,
    current_user: User=Depends(get_current_user),
    service: AccountService=Depends(get_account_service)
):
    return service.get_account(current_user, account_id)

@router.patch(
    "/{account_id}/block",
    response_model=AccountRead,
    dependencies=[Depends(require_roles(RoleName.MANAGER, RoleName.ADMIN))],
)
def block_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    return service.block_account(current_user, account_id)


@router.patch(
    "/{account_id}/unblock",
    response_model=AccountRead,
    dependencies=[Depends(require_roles(RoleName.MANAGER, RoleName.ADMIN))],
)
def unblock_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    return service.unblock_account(current_user, account_id)