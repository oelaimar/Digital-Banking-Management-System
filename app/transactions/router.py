from fastapi import APIRouter, Depends, status

from app.transactions.dependencies import get_transaction_service
from app.transactions.schemas import DepositCreate, TransactionRead, WithdrawalCreate
from app.transactions.service import TransactionService
from app.users.dependencies import get_current_user
from app.users.models import User

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("/deposits", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def deposit(
    data: DepositCreate,
    current_user: User = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service)
):
    return service.deposit(current_user, data)

@router.post("/withdrawals", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def withdraw(
    data: WithdrawalCreate,
    current_user: User = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service)
):
    return service.withdraw(current_user, data)