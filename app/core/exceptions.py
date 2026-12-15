class DBMSException(Exception):
    status_code = 400
    code = "DBMS_ERROR"
    
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
    
class UnauthorizedError(DBMSException):
    status_code = 401
    code = "UNAUTHENTICATED"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
        
class NotFoundError(DBMSException):
    status_code = 404
    code = "NOT_FOUND"
    
class ConflictError(DBMSException):
    status_code = 409
    code = "CONFLICT"

class ForbiddenError(DBMSException):
    status_code = 403
    code = "FORBIDDEN"

class BusinessRuleError(DBMSException):
    status_code = 422
    code = "BUSINESS_RULE"