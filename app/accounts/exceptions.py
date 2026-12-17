from app.core.exceptions import DBMSException

class AccountAlreadyExistsError(DBMSException):
    status_code = 409
    code = "ACCOUNT_ALREADY_EXISTS"
    
    def __init__(self, account_type: str) -> None:
        super().__init__(f"This client already has a {account_type} account")
    
class InvalidAccountOwnerError(DBMSException):
    status_code = 422
    code = "INVALID_ACCOUNT_OWNER"
    
    def __int__(self, reason: str) -> None:
        super().__init__(reason)
        
class AccountNotFoundError(DBMSException):
    status_code = 404
    code = "ACCOUNT_NOT_FOUND"
    
    def __init__(self) -> None:
        super().__init__("Account not found")
    
class AccountAccessDeniedError(DBMSException):
    status_code = 403
    code = "ACCOUNT_ACCESS_DENIED"
    
    def __init__(self) -> None:
        super().__init__("You do not have access to this account")

class AccountStatusConflictError(DBMSException):
    status_code = 409
    code = "ACCOUNT_STATUS_CONFLICT"
    
    def __init__(self, status: str) -> None:
        super().__init__(f"the account is already {status}")
        