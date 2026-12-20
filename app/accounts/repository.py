from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.accounts.models import Account, AccountType
from app.core.pagination import PaginationParams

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
    
    def get_by_id(self, account_id: int) -> Account | None:
        return self.db.get(Account, account_id)
    
    def list_by_user(self, user_id: int, params: PaginationParams) -> tuple[list[Account], int]:
        base = select(Account).where(Account.user_id == user_id)
        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        
        stmt = base.order_by(Account.opened_at.desc()).offset(params.offset).limit(params.size)
        return list(self.db.scalars(stmt).all()), total
    
    def save(self, account: Account) -> Account:
        return self.add(account)
    
    def get_by_id_for_update(self, account_id: int) -> Account | None:
        stmt = select(Account).where(Account.id == account_id).with_for_update()
        return self.db.scalar(stmt)
    
    def get_many_for_update(self, ids: list[int]) -> list[Account]:
        stmt = select(Account).where(Account.id.in_(ids)).order_by(Account.id).with_for_update()
        return self.db.scalars(stmt).all()
    
    def list_ids_by_user(self, user_id: int) -> list[int]:
        return list(self.db.scalars(select(Account.id).where(Account.user_id == user_id)).all())
    
