from app.accounts.schemas import AccountRead
from app.transactions.models import Transaction
from app.transactions.schemas import TransactionRead

def to_transaction_read(tx: Transaction, account: AccountRead) -> TransactionRead:
    return TransactionRead(
        id=tx.id,
        type=tx.type,
        amount=tx.amount,
        reason=tx.reason,
        created_at=tx.created_at,
        account_id=account.id,
        balance_after=account.balance,
    )
    
