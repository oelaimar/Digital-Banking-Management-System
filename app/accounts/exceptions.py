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