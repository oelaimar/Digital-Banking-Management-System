from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Account, AccountType

class AccountRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
    
    def get_by_user_and_type(self, user_id: int, type: AccountType) -> Account | None:
        stmt = select(Account).where(Account.id == user_id, Account.type == type)
        return self.db.scalar(stmt)
    
    def exists_by_number(self, number: str) -> bool:
        return self.db.scalar(select(Account).where(Account.account_number == number)) is not None
    
    def add(self, account: Account) -> Account:
        self.db.add(account)
        self.db.flush()
        self.db.refresh(account)
        return account