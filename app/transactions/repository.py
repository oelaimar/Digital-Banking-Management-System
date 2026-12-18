from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.transactions.models import Transaction, Withdrawal

class TransactionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
        
    def add(self, tx: Transaction) -> Transaction:
        self.db.add(tx)
        self.db.flush()
        self.db.refresh(tx)
        return tx
    
    def sum_withdrawals_since(self, account_id: int, since: datetime) -> Decimal:
        stmt = select(func.coalesce(func.sum(Withdrawal.amount), 0)).where(
            Withdrawal.account_id == account_id, Withdrawal.created_at >= since
        )
        return Decimal(self.db.scalar(stmt))