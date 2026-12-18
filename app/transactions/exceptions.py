from decimal import Decimal

from app.core.exceptions import DBMSException

class AccountBlockedError(DBMSException):
    status_code = 422
    code = "ACCOUNT_BLOCKED"
    
    def __init__(self) -> None:
        super().__init__("The account is blocked")
        
class InsufficientFundsError(DBMSException):
    status_code = 422
    code = "INSUFFICIENT_FUNDS"
    
    def __init__(self) -> None:
        super().__init__("Insufficient funds")
        
class OperationLimitExceededError(DBMSException):
    status_code = 422
    code = "OPERATION_LIMIT_EXCEEDED"
    
    def __init__(self, limit: Decimal) -> None:
        super().__init__(f"The maximum per withdrawal is {limit:.2f}")
        
class DailyLimitExceededError(DBMSException):
    status_code = 422
    code = "DAILY_LIMIT_EXCEEDED"
    
    def __init__(self, limit: Decimal, spent: Decimal) -> None:
        super().__init__(
            f"Daily withdrawal limit of {limit:.2f} exceeded (already withdrawn today: {spent:.2f})"
        )
        
class SameAccountTransferError(DBMSException):
    status_code = 422
    code = "SAME_ACCOUNT_TRANSFER"
    
    def __init__(self) -> None:
        super().__init__("Source and destination accounts must be different")