from app.accounts.schemas import AccountRead
from app.transactions.models import Transaction, Transfer
from app.transactions.schemas import TransactionRead, TransferRead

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
    
def to_transfer_read(tx: Transfer, source: AccountRead) -> TransferRead:
    return TransferRead(
        id=tx.id,
        type=tx.type,
        amount=tx.amount,
        reason=tx.reason,
        created_at=tx.created_at,
        source_account_id=tx.source_account_id,
        destination_account_id=tx.destination_account_id,
        source_balance_after=source.balance,
    )