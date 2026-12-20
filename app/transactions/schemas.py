from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, ConfigDict

from app.transactions.models import TransactionType

Amount = Annotated[Decimal, Field(gt=0, max_digits=15, decimal_places=2)]

class OperationCreate(BaseModel):
    account_id: int
    amount: Amount
    reason: str | None =Field(default=None, max_length=225)
    
class DepositCreate(OperationCreate):
    pass

class WithdrawalCreate(OperationCreate):
    pass

class TransactionRead(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    reason: str | None
    created_at: datetime
    account_id: int
    balance_after: Decimal
    
class TransferCreate(BaseModel):
    source_account_id: int
    destination_account_id: int
    amount: Amount
    reason: str | None = Field(default=None, max_length=225)

class TransferRead(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    reason: str | None
    created_at: datetime
    source_account_id: int
    destination_account_id: int
    source_balance_after: Decimal
    
class TransactionHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    type: TransactionType
    amount: Decimal
    reason: str | None
    created_at: datetime
    account_id: int | None = None # deposit / withdrawal
    source_account_id: int | None = None # transfer
    destination_account_id: int | None = None # transfer