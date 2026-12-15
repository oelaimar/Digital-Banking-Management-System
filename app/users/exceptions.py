from app.core.exceptions import ConflictError, NotFoundError

class UserNotFoundError(NotFoundError):
    code = "USER_NOT_FOUND"
    
class EmailAlreadyExistsError(ConflictError):
    code = "EMAIL_ALREADY_EXISTS"

class RoleNotFoundError(NotFoundError):
    code = "ROLE_NOT_FOUND"