from fastapi import APIRouter, Depends, status

from typing import Annotated

from app.transactions.dependencies import get_transaction_service
from app.transactions.schemas import DepositCreate, TransactionRead, TransferCreate, TransferRead, WithdrawalCreate, TransactionHistoryRead
from app.transactions.service import TransactionService
from app.auth.dependencies import get_current_user, require_roles
from app.users.models import User, RoleName
from app.core.pagination import PaginationParams, Page
from app.transactions.models import Transaction

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("/deposits", response_model=TransactionRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(RoleName.CLIENT))])
def deposit(
    data: DepositCreate,
    current_user: User = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service)
):
    return service.deposit(current_user, data)

@router.post("/withdrawals", response_model=TransactionRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(RoleName.CLIENT))])
def withdraw(
    data: WithdrawalCreate,
    current_user: User = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service)
):
    return service.withdraw(current_user, data)

@router.post("/transfers", response_model=TransferRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(RoleName.CLIENT))])
def transfer(
    data: TransferCreate,
    current_user: User = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service),
):
    return service.transfer(current_user, data)

@router.get("/me", response_model=Page[TransactionHistoryRead], dependencies=[Depends(require_roles(RoleName.CLIENT))])
def my_transactions(
    params: Annotated[PaginationParams, Depends()],
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[TransactionService, Depends(get_transaction_service)],
):
    items, total = service.my_history(current_user, params)
    return Page.create(items, total, params)


@router.get("/account/{account_id}", response_model=Page[TransactionHistoryRead])
def account_transactions(
    account_id: int,
    params: Annotated[PaginationParams, Depends()],
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[TransactionService, Depends(get_transaction_service)],
):
    items, total = service.history_for_account(current_user, account_id, params)
    return Page.create(items, total, params)