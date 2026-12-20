from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session, with_polymorphic

from app.transactions.models import Transaction, Withdrawal, Deposit, Transfer
from app.core.pagination import PaginationParams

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
    
    def list_by_accounts(self, account_ids: list[int], params: PaginationParams):
        tx = with_polymorphic(Transaction, [Deposit, Withdrawal, Transfer])
        cond = or_(
            tx.Deposit.account_id.in_(account_ids),
            tx.Withdrawal.account_id.in_(account_ids),
            tx.Transfer.source_account_id.in_(account_ids),
            tx.Transfer.destination_account_id.in_(account_ids),
        )
        total = self.db.scalar(select(func.count(tx.id)).where(cond)) or 0
        stmt = (
            select(tx).where(cond)
            .order_by(tx.created_at.desc(), tx.id.desc())
            .offset(params.offset)
            .limit(params.size)
        )
        return list(self.db.scalars(stmt).all()), total