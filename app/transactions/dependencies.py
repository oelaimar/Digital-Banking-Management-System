from fastapi import Depends
from sqlalchemy.orm import Session

from app.accounts.dependencies import get_account_service
from app.accounts.service import AccountService
from app.audit.dependencies import get_audit_service
from app.audit.service import AuditService
from app.core.database import get_db
from app.transactions.repository import TransactionRepository
from app.transactions.service import TransactionService
from app.transactions.service_impl import TransactionServiceImpl

def get_transaction_repository(db: Session = Depends(get_db)) -> TransactionRepository:
    return TransactionRepository(db)

def get_transaction_service(
    db: Session = Depends(get_db),
    repository: TransactionRepository = Depends(get_transaction_repository),
    account_service: AccountService = Depends(get_account_service),
    audit_service: AuditService = Depends(get_audit_service),
) -> TransactionService:
    return TransactionServiceImpl(db, repository, account_service, audit_service)