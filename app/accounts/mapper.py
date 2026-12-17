from app.accounts.models import Account
from app.accounts.schemas import AccountRead

def to_account_read(account: Account) -> AccountRead:
    return AccountRead.model_validate(account)

