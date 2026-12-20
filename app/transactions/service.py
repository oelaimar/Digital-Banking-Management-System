from abc import ABC, abstractmethod
from app.core.pagination import PaginationParams
from app.transactions.models import Transaction
from app.users.models import User

from app.transactions.schemas import DepositCreate, TransactionRead, WithdrawalCreate, TransferRead, TransferCreate
from app.users.models import User

class TransactionService(ABC):
    @abstractmethod
    def deposit(self, actor: User, data: DepositCreate) -> TransactionRead: ...
    
    @abstractmethod
    def withdraw(self, actor: User, data: WithdrawalCreate) -> TransactionRead: ...
    
    @abstractmethod
    def transfer(self, actor: User, data: TransferCreate) -> TransferRead: ...
    
    @abstractmethod
    def history_for_account(self, actor: User, account_id: int, params: PaginationParams) -> tuple[list[Transaction], int]: ...

    @abstractmethod
    def my_history(self, actor: User, params: PaginationParams) -> tuple[list[Transaction], int]: ...
