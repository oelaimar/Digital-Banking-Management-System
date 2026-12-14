from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class TransactionType(StrEnum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRANSFER = "TRANSFER"
    
class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_transaction_amount"),)
    
    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType, name="transaction_type"))
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    reason: Mapped[str | None] = mapped_column(String(225))
    
    __mapper_args__ = {"polymorphic_on" : "type"}
    
class Deposit(Transaction):
    __tablename__ = "deposits"
    __mapper_args__ = {
        "polymorphic_identity": TransactionType.DEPOSIT,
        "polymorphic_load": "selectin",
    }
    
    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id"), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)

class Withdrawal(Transaction):
    __tablename__ = "withdrawals"
    __mapper_args__ = {
        "polymorphic_identity": TransactionType.WITHDRAWAL,
        "polymorphic_load": "selectin",
    }

    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id"), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    
class Transfer(Transaction):
    __tablename__ = "transfers"
    __table_args__ = (
        CheckConstraint(
            "source_account_id <> destination_account_id", name="ck_transfer_distinct"
        ),
    )
    __mapper_args__ = {
        "polymorphic_identity": TransactionType.TRANSFER,
        "polymorphic_load": "selectin",
    }
    
    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id"), primary_key=True)
    source_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    destination_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    