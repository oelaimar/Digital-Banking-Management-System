from abc import ABC, abstractmethod

from app.transactions.schemas import DepositCreate, TransactionRead, WithdrawalCreate, TransferRead, TransferCreate
from app.users.models import User

class TransactionService(ABC):
    @abstractmethod
    def deposit(self, actor: User, data: DepositCreate) -> TransactionRead: ...
    
    @abstractmethod
    def withdraw(self, actor: User, data: WithdrawalCreate) -> TransactionRead: ...
    
    @abstractmethod
    def transfer(self, actor: User, data: TransferCreate) -> TransferRead: ...
