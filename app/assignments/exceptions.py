from app.core.exceptions import ConflictError, BusinessRuleError, ForbiddenError, DBMSException

class InvalidAssignmentError(BusinessRuleError):
    code = "INVALID_ASSIGNMENT"
    
class AssignmentAlreadyExistsError(ConflictError):
    code = "ALREADY_ASSIGNED"
    
class ClientNotAssignedError(DBMSException):
    status_code = 403
    code = "CLIENT_NOT_ASSIGNED"

    def __init__(self) -> None:
        super().__init__("This client is not assigned to you")