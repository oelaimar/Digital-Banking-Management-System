from app.core.exceptions import ConflictError, BusinessRuleError

class InvalidAssignmentError(BusinessRuleError):
    code = "INVALID_ASSIGNMENT"
    
class AssignmentAlreadyExistsError(ConflictError):
    code = "ALREADY_ASSIGNED"