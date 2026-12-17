from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.accounts.models import AccountStatus, AccountType

class AccountCreate(BaseModel):
    user_id: int
    type: AccountType
    
class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    account_number: str
    type: AccountType
    status: AccountStatus
    balance: Decimal
    opened_at: datetime
    user_id: int