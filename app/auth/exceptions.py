from app.core.exceptions import DBMSException

class InvalidCredentialsError(DBMSException):
    status_code = 401
    code = "INVALID_CREDENTIALS"
    
    def __init__(self):
        super().__init__("Incorrect email or password")

class MissingTokenError(DBMSException):
    status_code = 401
    code = "MISSING_TOKEN"
    
    def __init__(self):
        super().__init__("Authentication token is missing")
        
class InvalidTokenError(DBMSException):
    status_code = 401
    code = "INVALID_TOKEN"
    
    def __init__(self):
        super().__init__("Authentication token is invalid")
        
class ExpiredTokenError(DBMSException):
    status_code = 401
    code = "TOKEN_EXPIRED"
    
    def __init__(self):
        super().__init__("Authentication token has expired")

class WrongTokenTypeError(DBMSException):
    status_code = 401
    code = "WRONG_TOKEN_TYPE"
    
    def __init__(self):
        super().__init__("This type of token cannot be used here")
        
class UserBlockedError(DBMSException):
    status_code = 403
    code = "USER_BLOCKED"
    
    def __init__(self):
        super().__init__("This user is blocked")
        
