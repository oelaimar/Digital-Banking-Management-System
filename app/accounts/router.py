from fastapi import APIRouter, Depends, status

from app.accounts.dependencies import get_account_service
from app.accounts.schemas import AccountCreate, AccountRead
from app.accounts.service import AccountService
from app.users.dependencies import get_current_user, require_roles
from app.users.models import RoleName, User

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