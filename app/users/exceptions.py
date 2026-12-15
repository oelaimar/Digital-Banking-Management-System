from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError

class UserNotFoundError(NotFoundError):
    code = "USER_NOT_FOUND"
    
class EmailAlreadyExistsError(ConflictError):
    code = "EMAIL_ALREADY_EXISTS"

class RoleNotFoundError(NotFoundError):
    code = "ROLE_NOT_FOUND"
    
class InvalidUserOperationError(BusinessRuleError):
    code = "INVALID_USER_OPERATION"


class UserStatusConflictError(ConflictError):
    code = "USER_STATUS_UNCHANGED"